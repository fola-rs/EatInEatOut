from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, field_validator
from typing import Optional
from contextlib import asynccontextmanager
import json
import sqlite3
import os
from datetime import datetime, date, timedelta

import recipe_matching as rx                      # pure matching / scaling logic
from seed_recipes import R as SEED_RECIPES  # bundled starter recipes

def _validate_date(v):
    """Return v as 'YYYY-MM-DD', None for blank, or raise ValueError (-> HTTP 422)."""
    if v is None or v == "":
        return None
    datetime.strptime(v, "%Y-%m-%d")  # raises ValueError if malformed
    return v

# ── Request body models ──────────────────────────────────────────────────────
# FastAPI uses Pydantic models instead of request.get_json() to parse and
# validate incoming JSON bodies — if a required field is missing, FastAPI
# automatically returns a 422 error before your function even runs.

class ListCreate(BaseModel):
    title: str
    content: str

# Field(...) adds constraints on top of the type: Pydantic rejects a negative
# quantity or an over-long name with a 422 before our code ever runs.
# The date validator makes sure expires_at is a real YYYY-MM-DD date (or empty).
class PantryItemCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    category: str = "other"
    quantity: float = Field(default=1, ge=0)
    unit: str = ""
    expires_at: Optional[str] = None

    @field_validator("expires_at")
    @classmethod
    def check_date(cls, v):
        return _validate_date(v)

class PantryItemUpdate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    category: str
    quantity: float = Field(ge=0)
    unit: str
    expires_at: Optional[str] = None

    @field_validator("expires_at")
    @classmethod
    def check_date(cls, v):
        return _validate_date(v)

# ── App setup ────────────────────────────────────────────────────────────────

# lifespan replaces Flask's if __name__ == "__main__" init call;
# init_db() runs once when the server starts, before any requests are handled.
@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield

app = FastAPI(lifespan=lifespan)

# Allow the React dev server (port 3000) to call this API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# EATINEATOUT_DB lets the tests point at a throwaway database so they never
# touch (or depend on) the developer's real pantry data.
DB_PATH = os.environ.get(
    "EATINEATOUT_DB", os.path.join(os.path.dirname(__file__), "grocery.db")
)

# ── Database helpers ─────────────────────────────────────────────────────────

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS lists (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            title      TEXT NOT NULL,
            content    TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS pantry_items (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            name       TEXT NOT NULL,
            category   TEXT NOT NULL DEFAULT 'other',
            quantity   REAL NOT NULL DEFAULT 1,
            unit       TEXT NOT NULL DEFAULT '',
            expires_at TEXT,
            added_at   TEXT NOT NULL
        )
    """)
    # Recipes: ingredients/nutrition/steps/tags are stored as JSON text because
    # they are always read together with the recipe (no need for join tables).
    conn.execute("""
        CREATE TABLE IF NOT EXISTS recipes (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            name       TEXT NOT NULL UNIQUE,
            servings   INTEGER NOT NULL,
            tags       TEXT NOT NULL,
            ingredients TEXT NOT NULL,
            nutrition  TEXT NOT NULL,
            steps      TEXT NOT NULL
        )
    """)
    # One row per planned meal. UNIQUE(plan_date, meal) = one recipe per slot;
    # re-assigning a slot replaces it (INSERT OR REPLACE below).
    conn.execute("""
        CREATE TABLE IF NOT EXISTS meal_plan (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            plan_date TEXT NOT NULL,
            meal      TEXT NOT NULL,
            recipe_id INTEGER NOT NULL REFERENCES recipes(id),
            servings  INTEGER NOT NULL DEFAULT 2,
            UNIQUE(plan_date, meal)
        )
    """)
    # The shopping list you tick off in the store.
    conn.execute("""
        CREATE TABLE IF NOT EXISTS grocery_items (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            name     TEXT NOT NULL,
            quantity REAL NOT NULL DEFAULT 1,
            unit     TEXT NOT NULL DEFAULT '',
            checked  INTEGER NOT NULL DEFAULT 0
        )
    """)
    # Records what happened to food that left the pantry (food-waste tracker).
    conn.execute("""
        CREATE TABLE IF NOT EXISTS food_log (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            name      TEXT NOT NULL,
            quantity  REAL NOT NULL,
            unit      TEXT NOT NULL,
            outcome   TEXT NOT NULL,      -- 'used' or 'wasted'
            logged_at TEXT NOT NULL
        )
    """)
    # Seed the bundled recipes once (INSERT OR IGNORE skips ones already there).
    for r in SEED_RECIPES:
        conn.execute(
            "INSERT OR IGNORE INTO recipes (name, servings, tags, ingredients, nutrition, steps) VALUES (?,?,?,?,?,?)",
            (r["name"], r["servings"], json.dumps(r["tags"]), json.dumps(r["ingredients"]),
             json.dumps(r["nutrition"]), json.dumps(r["steps"])),
        )
    conn.commit()
    conn.close()

def recipe_from_row(row):
    """Turn a recipes row into a dict, decoding the JSON text columns."""
    d = dict(row)
    for col in ("tags", "ingredients", "nutrition", "steps"):
        d[col] = json.loads(d[col])
    return d

def load_pantry(conn):
    return [dict(r) for r in conn.execute("SELECT * FROM pantry_items")]

def expiring_items(pantry):
    """Pantry rows expiring within 3 days (or already expired)."""
    limit = (date.today() + timedelta(days=3)).isoformat()
    return [p for p in pantry if p["expires_at"] and p["expires_at"] <= limit]

# ── List routes ──────────────────────────────────────────────────────────────
# In FastAPI: return plain dicts/lists — no jsonify() needed.
# Path params go in curly braces {list_id} and are typed in the function sig.
# Errors use raise HTTPException(...) instead of return ..., 400.

@app.get("/api/lists")
def get_lists():
    conn = get_db()
    rows = conn.execute("SELECT * FROM lists ORDER BY created_at DESC").fetchall()
    conn.close()
    return [dict(r) for r in rows]

@app.post("/api/lists", status_code=201)
def create_list(data: ListCreate):
    # Pydantic already confirmed title/content exist; still reject blank strings.
    title   = data.title.strip()
    content = data.content.strip()
    if not title or not content:
        raise HTTPException(status_code=400, detail="Title and content are required")
    created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn = get_db()
    conn.execute(
        "INSERT INTO lists (title, content, created_at) VALUES (?, ?, ?)",
        (title, content, created_at),
    )
    conn.commit()
    conn.close()
    return {"message": "List saved successfully"}

@app.delete("/api/lists/{list_id}")
def delete_list(list_id: int):
    conn = get_db()
    conn.execute("DELETE FROM lists WHERE id = ?", (list_id,))
    conn.commit()
    conn.close()
    return {"message": "List deleted"}

# ── Pantry routes ────────────────────────────────────────────────────────────
# IMPORTANT: /expiring-soon must be defined BEFORE /{item_id} — same reason
# as Flask, FastAPI also tries to match routes top-to-bottom.

# Route 5 – GET /api/pantry/expiring-soon
@app.get("/api/pantry/expiring-soon")
def get_expiring_soon():
    conn = get_db()
    rows = conn.execute("""
        SELECT * FROM pantry_items
        WHERE expires_at IS NOT NULL
          AND expires_at <= date('now', '+3 days')
        ORDER BY expires_at ASC
    """).fetchall()
    conn.close()
    return [dict(r) for r in rows]


# Route 1 – GET /api/pantry
@app.get("/api/pantry")
def get_pantry_items():
    conn = get_db()
    rows = conn.execute(
        "SELECT * FROM pantry_items ORDER BY category, name"  # fixed: 'then' is not valid SQL
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


# Route 2 – POST /api/pantry
@app.post("/api/pantry", status_code=201)
def create_pantry_item(data: PantryItemCreate):
    # Pydantic already parsed all fields; just check name isn't blank after strip.
    name = data.name.strip()
    if not name:
        raise HTTPException(status_code=400, detail="Name is required")

    added_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn = get_db()
    cursor = conn.execute(
        """
        INSERT INTO pantry_items (name, category, quantity, unit, expires_at, added_at)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (name, data.category, data.quantity, data.unit, data.expires_at, added_at),
    )
    conn.commit()
    conn.close()
    return {"id": cursor.lastrowid, "message": "Pantry item created successfully"}


# Route 3 – PUT /api/pantry/{item_id}
# data fields come in via PantryItemUpdate model — access them as data.field_name
@app.put("/api/pantry/{item_id}")
def update_pantry_item(item_id: int, data: PantryItemUpdate):
    conn = get_db()
    cursor = conn.execute(
        # The 5 SET fields map to the first 5 ?s; item_id maps to the WHERE ?.
        "UPDATE pantry_items SET name=?, category=?, quantity=?, unit=?, expires_at=? WHERE id=?",
        (data.name.strip(), data.category, data.quantity, data.unit, data.expires_at, item_id),
    )
    conn.commit()
    changed = cursor.rowcount  # 0 means no row had that id
    conn.close()
    if changed == 0:
        raise HTTPException(status_code=404, detail="Pantry item not found")
    return {"message": "Pantry item updated successfully"}


# Route 4 – DELETE /api/pantry/{item_id}
@app.delete("/api/pantry/{item_id}")
def delete_pantry_item(item_id: int):
    conn = get_db()
    # Food-waste tracker: remember what we're deleting. If it was already past
    # its expiry date it counts as 'wasted', otherwise as 'used'.
    row = conn.execute("SELECT * FROM pantry_items WHERE id=?", (item_id,)).fetchone()
    if row is not None:
        expired = bool(row["expires_at"]) and row["expires_at"] < date.today().isoformat()
        conn.execute(
            "INSERT INTO food_log (name, quantity, unit, outcome, logged_at) VALUES (?,?,?,?,?)",
            (row["name"], row["quantity"], row["unit"], "wasted" if expired else "used",
             datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
    cursor = conn.execute(
        # The DELETE SQL statement removes the item with the specified id.
        "DELETE FROM pantry_items WHERE id=?",
        (item_id,)
    )
    conn.commit()
    deleted = cursor.rowcount
    conn.close()
    if deleted == 0:
        raise HTTPException(status_code=404, detail="Pantry item not found")
    return {"message": "Pantry item deleted successfully"}
# ── Entry point ──────────────────────────────────────────────────────────────

# Run with: uvicorn app:app --reload --port 5000
# (init_db is called automatically via the lifespan handler above)


# ═════════════════════════════════════════════════════════════════════════════
# Recipes  (Sprint 1: search + details,  Sprint 2: suggestions + servings)
# Route order matters: /suggestions must be declared before /{recipe_id}.
# ═════════════════════════════════════════════════════════════════════════════

DIETS = {"vegetarian", "vegan", "gluten-free", "dairy-free"}

def _check_diet(diet):
    if diet and diet not in DIETS:
        raise HTTPException(status_code=422, detail=f"diet must be one of {sorted(DIETS)}")

@app.get("/api/recipes")
def search_recipes(q: str = "", diet: Optional[str] = None):
    """Search by recipe name OR ingredient (e.g. ?q=chicken), filter by ?diet=vegan."""
    _check_diet(diet)
    conn = get_db()
    rows = [recipe_from_row(r) for r in conn.execute("SELECT * FROM recipes ORDER BY name")]
    conn.close()
    q = q.strip().lower()
    out = []
    for r in rows:
        if diet and diet not in r["tags"]:
            continue
        if q and q not in r["name"].lower() and not any(rx.names_match(q, i["name"]) for i in r["ingredients"]):
            continue
        out.append({k: r[k] for k in ("id", "name", "servings", "tags", "nutrition")})
    return out

@app.get("/api/recipes/suggestions")
def suggest_recipes(servings: Optional[int] = Query(None, ge=1, le=20), diet: Optional[str] = None):
    """Rank recipes by how much of them the pantry already covers.

    score = coverage (0..1)  +  0.25 per expiring item the recipe would use up
    so recipes that save food about to go off float to the top.
    """
    _check_diet(diet)
    conn = get_db()
    pantry = load_pantry(conn)
    rows = [recipe_from_row(r) for r in conn.execute("SELECT * FROM recipes")]
    conn.close()
    expiring = expiring_items(pantry)
    results = []
    for r in rows:
        if diet and diet not in r["tags"]:
            continue
        n = servings or r["servings"]
        a = rx.analyse_recipe(r, pantry, factor=n / r["servings"])
        uses = rx.expiring_overlap(r, expiring)
        results.append({
            "id": r["id"], "name": r["name"], "tags": r["tags"], "servings": n,
            "coverage": a["coverage"], "have": a["have"], "total": a["total"],
            "missing": [i["name"] for i in a["ingredients"] if i["status"] != "have"],
            "uses_expiring": uses,
            "score": round(a["coverage"] + 0.25 * len(uses), 3),
            "nutrition": rx.scale_nutrition(r["nutrition"], n),
        })
    results.sort(key=lambda x: (-x["score"], x["name"]))
    return results

@app.get("/api/recipes/{recipe_id}")
def get_recipe(recipe_id: int, servings: Optional[int] = Query(None, ge=1, le=50)):
    """Full details. ?servings=N rescales quantities and nutrition totals."""
    conn = get_db()
    row = conn.execute("SELECT * FROM recipes WHERE id=?", (recipe_id,)).fetchone()
    pantry = load_pantry(conn)
    conn.close()
    if row is None:
        raise HTTPException(status_code=404, detail="Recipe not found")
    r = recipe_from_row(row)
    n = servings or r["servings"]
    a = rx.analyse_recipe(r, pantry, factor=n / r["servings"])
    return {
        "id": r["id"], "name": r["name"], "tags": r["tags"], "steps": r["steps"],
        "base_servings": r["servings"], "servings": n,
        "ingredients": a["ingredients"], "coverage": a["coverage"],
        "nutrition": rx.scale_nutrition(r["nutrition"], n),
    }

# ═════════════════════════════════════════════════════════════════════════════
# 7-day meal planner
# ═════════════════════════════════════════════════════════════════════════════

MEALS = ("breakfast", "lunch", "dinner")

class PlanEntry(BaseModel):
    plan_date: str
    meal: str
    recipe_id: int
    servings: int = Field(default=2, ge=1, le=20)

    @field_validator("plan_date")
    @classmethod
    def check_date(cls, v):
        if _validate_date(v) is None:
            raise ValueError("plan_date is required")
        return v

    @field_validator("meal")
    @classmethod
    def check_meal(cls, v):
        if v not in MEALS:
            raise ValueError(f"meal must be one of {MEALS}")
        return v

def _week_dates(start):
    s = datetime.strptime(start, "%Y-%m-%d").date()
    return [(s + timedelta(days=i)).isoformat() for i in range(7)]

@app.get("/api/meal-plan")
def get_meal_plan(start: Optional[str] = None):
    """The 7 days beginning at ?start=YYYY-MM-DD (default today)."""
    start = _validate_date(start) or date.today().isoformat()
    days = _week_dates(start)
    conn = get_db()
    rows = conn.execute(
        """SELECT m.id, m.plan_date, m.meal, m.servings, m.recipe_id, r.name AS recipe_name
           FROM meal_plan m JOIN recipes r ON r.id = m.recipe_id
           WHERE m.plan_date BETWEEN ? AND ?""", (days[0], days[-1])).fetchall()
    conn.close()
    by_day = {d: {} for d in days}
    for r in rows:
        by_day[r["plan_date"]][r["meal"]] = dict(r)
    return {"start": start, "days": [{"date": d, "meals": by_day[d]} for d in days]}

@app.put("/api/meal-plan")
def set_meal(entry: PlanEntry):
    """Put a recipe in a slot (replaces whatever was there)."""
    conn = get_db()
    if conn.execute("SELECT 1 FROM recipes WHERE id=?", (entry.recipe_id,)).fetchone() is None:
        conn.close()
        raise HTTPException(status_code=404, detail="Recipe not found")
    conn.execute(
        "INSERT OR REPLACE INTO meal_plan (plan_date, meal, recipe_id, servings) VALUES (?,?,?,?)",
        (entry.plan_date, entry.meal, entry.recipe_id, entry.servings))
    conn.commit()
    conn.close()
    return {"message": "Meal planned"}

@app.delete("/api/meal-plan/{entry_id}")
def clear_meal(entry_id: int):
    conn = get_db()
    cur = conn.execute("DELETE FROM meal_plan WHERE id=?", (entry_id,))
    conn.commit()
    conn.close()
    if cur.rowcount == 0:
        raise HTTPException(status_code=404, detail="Plan entry not found")
    return {"message": "Meal removed"}

@app.post("/api/meal-plan/auto-fill")
def auto_fill_plan(start: Optional[str] = None, servings: int = Query(2, ge=1, le=20), diet: Optional[str] = None):
    """Fill empty DINNER slots for the week with a heuristic planner.

    Greedy: for each empty day pick the best-scoring recipe (pantry coverage +
    expiring bonus) that hasn't been used yet this week - and after each pick,
    pretend the ingredients were consumed so the next pick is judged fairly.
    This is a rule-based planner, not a language model.
    """
    _check_diet(diet)
    start = _validate_date(start) or date.today().isoformat()
    days = _week_dates(start)
    conn = get_db()
    pantry = load_pantry(conn)
    recs = [recipe_from_row(r) for r in conn.execute("SELECT * FROM recipes")]
    taken = {r["plan_date"] for r in conn.execute(
        "SELECT plan_date FROM meal_plan WHERE meal='dinner' AND plan_date BETWEEN ? AND ?", (days[0], days[-1]))}
    used_ids = {r["recipe_id"] for r in conn.execute(
        "SELECT recipe_id FROM meal_plan WHERE plan_date BETWEEN ? AND ?", (days[0], days[-1]))}
    filled = []
    for day in days:
        if day in taken:
            continue
        expiring = expiring_items(pantry)
        best, best_score = None, -1
        for r in recs:
            if r["id"] in used_ids or (diet and diet not in r["tags"]):
                continue
            a = rx.analyse_recipe(r, pantry, factor=servings / r["servings"])
            score = a["coverage"] + 0.25 * len(rx.expiring_overlap(r, expiring))
            if score > best_score:
                best, best_score = r, score
        if best is None:
            break
        conn.execute("INSERT OR REPLACE INTO meal_plan (plan_date, meal, recipe_id, servings) VALUES (?,?,?,?)",
                     (day, "dinner", best["id"], servings))
        used_ids.add(best["id"])
        filled.append({"date": day, "recipe": best["name"]})
        rx.consume(pantry, best, servings / best["servings"])  # so later days don't double-count
    conn.commit()
    conn.close()
    return {"filled": filled}

# ═════════════════════════════════════════════════════════════════════════════
# Grocery list: only what the plan needs minus what you already own
# ═════════════════════════════════════════════════════════════════════════════

class GroceryCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    quantity: float = Field(default=1, ge=0)
    unit: str = ""

class GroceryUpdate(BaseModel):
    checked: bool

def _missing_for_week(conn, start):
    days = _week_dates(start)
    pantry = load_pantry(conn)
    plan = conn.execute("SELECT recipe_id, servings FROM meal_plan WHERE plan_date BETWEEN ? AND ?",
                        (days[0], days[-1])).fetchall()
    # Treat the whole week as one shop: each planned recipe draws down the same
    # pantry, so two recipes needing eggs don't both count the same 3 eggs.
    analyses = []
    for p in plan:
        r = recipe_from_row(conn.execute("SELECT * FROM recipes WHERE id=?", (p["recipe_id"],)).fetchone())
        a = rx.analyse_recipe(r, pantry, factor=p["servings"] / r["servings"])
        analyses.append(a)
        rx.consume(pantry, r, p["servings"] / r["servings"])  # next recipe sees less stock
    return rx.aggregate_missing(analyses), len(plan)

@app.get("/api/grocery/preview")
def grocery_preview(start: Optional[str] = None):
    """What you'd need to buy for the 7 days from ?start (does not save)."""
    start = _validate_date(start) or date.today().isoformat()
    conn = get_db()
    missing, meals = _missing_for_week(conn, start)
    conn.close()
    return {"meals_planned": meals, "items": missing}

@app.post("/api/grocery/generate", status_code=201)
def grocery_generate(start: Optional[str] = None):
    """Replace the unchecked grocery list with what the week's plan is missing."""
    start = _validate_date(start) or date.today().isoformat()
    conn = get_db()
    missing, meals = _missing_for_week(conn, start)
    conn.execute("DELETE FROM grocery_items WHERE checked = 0")
    for m in missing:
        conn.execute("INSERT INTO grocery_items (name, quantity, unit) VALUES (?,?,?)",
                     (m["name"], m["quantity"], m["unit"]))
    conn.commit()
    conn.close()
    return {"meals_planned": meals, "added": len(missing)}

@app.get("/api/grocery")
def get_grocery():
    conn = get_db()
    rows = conn.execute("SELECT * FROM grocery_items ORDER BY checked, name").fetchall()
    conn.close()
    return [{**dict(r), "checked": bool(r["checked"])} for r in rows]

@app.post("/api/grocery", status_code=201)
def add_grocery(data: GroceryCreate):
    conn = get_db()
    cur = conn.execute("INSERT INTO grocery_items (name, quantity, unit) VALUES (?,?,?)",
                       (data.name.strip(), data.quantity, data.unit))
    conn.commit()
    conn.close()
    return {"id": cur.lastrowid}

@app.patch("/api/grocery/{item_id}")
def tick_grocery(item_id: int, data: GroceryUpdate):
    """Tick / untick an item while shopping."""
    conn = get_db()
    cur = conn.execute("UPDATE grocery_items SET checked=? WHERE id=?", (int(data.checked), item_id))
    conn.commit()
    conn.close()
    if cur.rowcount == 0:
        raise HTTPException(status_code=404, detail="Grocery item not found")
    return {"message": "updated"}

@app.delete("/api/grocery/{item_id}")
def delete_grocery(item_id: int):
    conn = get_db()
    cur = conn.execute("DELETE FROM grocery_items WHERE id=?", (item_id,))
    conn.commit()
    conn.close()
    if cur.rowcount == 0:
        raise HTTPException(status_code=404, detail="Grocery item not found")
    return {"message": "deleted"}

@app.post("/api/grocery/checkout")
def grocery_checkout():
    """Finish shopping: ticked items move into the pantry, then leave the list."""
    conn = get_db()
    rows = conn.execute("SELECT * FROM grocery_items WHERE checked=1").fetchall()
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    for r in rows:
        conn.execute(
            "INSERT INTO pantry_items (name, category, quantity, unit, expires_at, added_at) VALUES (?,?,?,?,?,?)",
            (r["name"], "other", r["quantity"], r["unit"], None, now))
    conn.execute("DELETE FROM grocery_items WHERE checked=1")
    conn.commit()
    conn.close()
    return {"moved_to_pantry": len(rows)}


# ═════════════════════════════════════════════════════════════════════════════
# Food-waste tracker
# ═════════════════════════════════════════════════════════════════════════════

@app.get("/api/waste/summary")
def waste_summary():
    """How much food you used vs. let expire, plus the most-wasted items."""
    conn = get_db()
    counts = {r["outcome"]: r["n"] for r in conn.execute(
        "SELECT outcome, COUNT(*) AS n FROM food_log GROUP BY outcome")}
    top = [dict(r) for r in conn.execute(
        """SELECT name, COUNT(*) AS times FROM food_log WHERE outcome='wasted'
           GROUP BY name ORDER BY times DESC, name LIMIT 5""")]
    conn.close()
    used, wasted = counts.get("used", 0), counts.get("wasted", 0)
    total = used + wasted
    return {
        "used": used, "wasted": wasted,
        "waste_rate": round(wasted / total, 3) if total else 0.0,
        "most_wasted": top,
    }


# ═════════════════════════════════════════════════════════════════════════════
# Photo -> pantry  (PyTorch image classifier, see food_vision.py and ml/train_food_model_colab.ipynb)
# ═════════════════════════════════════════════════════════════════════════════
import food_vision as vision  # (kept short: vision.scan(), vision.classify())
from fastapi import File, UploadFile

MAX_UPLOAD = 8 * 1024 * 1024  # 8 MB is plenty for a phone photo

@app.get("/api/vision/info")
def vision_info():
    """Is the model usable, and how accurate was it on held-out test images?"""
    try:
        vision._load()
        available = True
    except vision.VisionUnavailable:
        available = False
    return {"available": available, "metrics": vision.model_info()}

async def _read_photo(file):
    data = await file.read()
    if len(data) > MAX_UPLOAD:
        raise HTTPException(status_code=413, detail="Image too large (max 8 MB)")
    return data

@app.post("/api/vision/classify")
async def vision_classify(file: UploadFile = File(...)):
    """Upload a photo of one food; get back the model's top guesses."""
    data = await _read_photo(file)
    try:
        return {"predictions": vision.classify(data)}
    except vision.VisionUnavailable as e:
        raise HTTPException(status_code=503, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/api/vision/scan")
async def vision_scan(file: UploadFile = File(...)):
    """Upload a photo of several foods (a fridge shelf, a shopping bag); get back each one found."""
    data = await _read_photo(file)
    try:
        return {"items": vision.scan(data)}
    except vision.VisionUnavailable as e:
        raise HTTPException(status_code=503, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
