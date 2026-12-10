"""Pure functions for matching recipes against the pantry.

No database or web code here – just data in, data out – so every function can
be unit-tested directly (see test_recipe_matching.py).
"""
import re

# ── Unit handling ────────────────────────────────────────────────────────────
# Everything is converted to a base unit so "1 kg" and "500 g" can be compared.
#   mass   -> grams        volume -> millilitres        count -> pieces
_TO_BASE = {
    "g": ("mass", 1), "kg": ("mass", 1000),
    "ml": ("volume", 1), "l": ("volume", 1000),
    "tsp": ("volume", 5), "tbsp": ("volume", 15), "cup": ("volume", 240),
    "": ("count", 1),
}
# Seasoning-type units: a pantry that has the item at all is "enough".
_SEASONING_UNITS = {"tsp", "tbsp"}


def to_base(quantity, unit):
    """(quantity, unit) -> (dimension, amount in base unit)."""
    dim, factor = _TO_BASE.get((unit or "").lower(), ("count", 1))
    return dim, quantity * factor


# ── Name matching ────────────────────────────────────────────────────────────
def _tokens(name):
    """'Chicken Breasts' -> {'chicken', 'breast'}  (lowercase, naive singular)."""
    words = re.findall(r"[a-z]+", name.lower())
    out = set()
    for w in words:
        if w.endswith("ies") and len(w) > 4:
            w = w[:-3] + "y"           # berries -> berry
        elif w.endswith("oes"):
            w = w[:-2]                 # tomatoes -> tomato
        elif w.endswith("s") and not w.endswith("ss") and len(w) > 3:
            w = w[:-1]                 # eggs -> egg
        out.add(w)
    return out


def names_match(a, b):
    """True if one name's words are all contained in the other's.

    'chicken' matches 'chicken breast'; 'egg' matches 'eggs'.  Side effect:
    'butter' also matches 'peanut butter'.  That is an accepted trade-off - a
    false 'you have it' is less annoying than wrongly hiding a recipe.
    """
    ta, tb = _tokens(a), _tokens(b)
    return bool(ta) and bool(tb) and (ta <= tb or tb <= ta)


# ── Core: compare one recipe to the pantry ───────────────────────────────────
def analyse_recipe(recipe, pantry, factor=1.0):
    """Return per-ingredient status and a coverage score.

    recipe  – dict from the recipes table (ingredients is a list of dicts)
    pantry  – list of pantry row dicts (name, quantity, unit, expires_at)
    factor  – servings multiplier (servings wanted / recipe servings)
    """
    rows, have_count = [], 0
    for ing in recipe["ingredients"]:
        need_dim, need_amt = to_base(ing["quantity"] * factor, ing["unit"])
        owned_amt, found, same_dim = 0.0, False, False
        for p in pantry:
            if p["quantity"] > 0 and names_match(ing["name"], p["name"]):
                found = True
                dim, amt = to_base(p["quantity"], p["unit"])
                if dim == need_dim:
                    same_dim = True
                    owned_amt += amt
        # Decide "have it" – generous when units can't be compared.
        if not found:
            status, missing = "missing", ing["quantity"] * factor
        elif ing["unit"] in _SEASONING_UNITS or not same_dim:
            status, missing = "have", 0.0            # can't compare -> assume enough
        elif owned_amt >= need_amt:
            status, missing = "have", 0.0
        else:
            status = "partial"
            # shortfall converted back into the recipe's own unit
            _, f = _TO_BASE.get(ing["unit"], ("count", 1))
            missing = (need_amt - owned_amt) / f
        if status == "have":
            have_count += 1
        rows.append({
            "name": ing["name"], "unit": ing["unit"],
            "needed": round(ing["quantity"] * factor, 2),
            "missing": round(missing, 2), "status": status,
        })
    total = len(rows)
    return {
        "ingredients": rows,
        "have": have_count, "total": total,
        "coverage": round(have_count / total, 3) if total else 0.0,
    }


def scale_nutrition(nutrition, servings):
    """Nutrition is stored per serving; return per-serving and total for N servings."""
    return {
        "per_serving": nutrition,
        "total": {k: round(v * servings, 1) for k, v in nutrition.items()},
    }


def expiring_overlap(recipe, pantry_expiring):
    """Names of expiring pantry items this recipe would use up."""
    hits = []
    for p in pantry_expiring:
        if any(names_match(i["name"], p["name"]) for i in recipe["ingredients"]):
            hits.append(p["name"])
    return hits


def aggregate_missing(analyses):
    """Merge missing amounts across recipes -> [{name, quantity, unit}] to buy.

    Same name+unit are summed (2 recipes needing 200 g rice -> 400 g).
    """
    merged = {}
    for a in analyses:
        for row in a["ingredients"]:
            if row["missing"] > 0:
                key = (row["name"].lower(), row["unit"])
                merged[key] = merged.get(key, 0) + row["missing"]
    return [
        {"name": n, "quantity": round(q, 2), "unit": u}
        for (n, u), q in sorted(merged.items())
    ]


def consume(pantry, recipe, factor=1.0):
    """Subtract what a recipe uses from the (in-memory) pantry list.

    Lets the planner and grocery generator treat a week as ONE shopping trip:
    after recipe #1 uses the eggs, recipe #2 sees fewer eggs.  Mutates `pantry`.
    If units can't be compared the matching item is treated as used up.
    """
    for ing in recipe["ingredients"]:
        need_dim, need_amt = to_base(ing["quantity"] * factor, ing["unit"])
        for item in pantry:
            if not names_match(ing["name"], item["name"]):
                continue
            dim, have_amt = to_base(item["quantity"], item["unit"])
            if dim != need_dim:
                item["quantity"] = 0
                continue
            _, item_factor = _TO_BASE.get((item["unit"] or "").lower(), ("count", 1))
            item["quantity"] = max(0.0, (have_amt - need_amt) / item_factor)
            break  # one pantry item is enough to satisfy this ingredient
