# Change log & code walkthrough

Every push to `dev` gets an entry here. Each entry has:
- **Human note** – plain-English: what changed, why, what to try in the app.
- **Code tour** – which files, and how the important parts work.
- **AI-assisted?** – honest label for which parts were written with AI help,
  so you can explain them confidently in an interview.

Newest first.

## Push 5 — Trained image model (with honest numbers)

**Human note.** The food-photo classifier is trained and committed
(`backend/ml/head.pt`, 45 MB; metrics in `backend/ml/metrics.json`). Result on
623 test photos the model never saw during training or epoch selection:
**84.9% top-1 accuracy, 96.6% top-5** across 36 fruit/vegetable classes.
That is *below* the "~90%" on the CV draft, so the CV should say what is true:
"~85% top-1 / ~97% top-5 on a held-out test set" (or ~85%).

How I got there, in order (each time the test set was only read at the end):
1. Frozen ResNet-18 + linear head: 84.1% test (overfit).
2. + fine-tune layer4 with crop/flip augmentation: 86.7% test, val 83.8%.
3. + fine-tune layer3 too, 20 epochs: 84.9% test, val 84.6%.
I kept #3 because it had the best *validation* score; picking #2 because its
test score is higher would be choosing on the test set. The gap between #2 and
#3 (about 2 points on 623 images) is within noise. The dataset also looks like
scraped web photos with some label noise, which limits the ceiling.

**Code tour:** `ml/train.py` (parallel decode+cache, augmentation, validation
split, best-epoch selection), `vision.py` (loads `head.pt`, same preprocessing).
A 12-photo spot check through the serving code got 12/12 right.

**AI-assisted?** Yes – written with Claude's help; training run locally on CPU.

---

## Push 4 — Photo-to-pantry plumbing, README, optional ML requirements

**Human note.** Adds the "Photograph Food" page and the backend endpoints
behind it (`/api/vision/info`, `/api/vision/classify`), plus `ml/train.py`
(transfer learning: frozen ImageNet ResNet-18 + a trained linear head on 36
fruit/veg classes, evaluated on a held-out test split). PyTorch is *optional*:
without it the endpoint returns 503 with a clear message and the rest of the
app is unaffected. The accuracy number is **not claimed here** – it will be
recorded in `ml/metrics.json` only after the training run finishes.

**Code tour**
- `backend/vision.py` – lazy-imports torch, caches the loaded model,
  `classify()` returns top-5 with confidences.
- `backend/ml/train.py` – extracts features once, trains the head with a
  validation split for early stopping, touches the test set once at the end.
- `frontend/src/pages/Scan.js` – uploads via `FormData`, shows guesses with
  tick boxes (user confirms), then POSTs to the pantry.
- `requirements.txt` gained `python-multipart` + `pillow`; torch lives in
  `requirements-ml.txt` so CI stays fast.

**AI-assisted?** Yes – written with Claude's help.

---

## Push 3 — Screens for recipes, planner, grocery list and waste tracker

**Human note.** The app now has the whole loop on screen. Home menu is ordered
as: 1 Pantry → 2 Find Recipes → 3 Plan My Week → 4 Grocery List. Recipes has a
"Suggested for my pantry" tab (shows e.g. *You have 3/4 ingredients*, what's
missing, and a badge if it uses up food about to expire) and a search tab with
a dietary filter. A recipe page lets you change servings with +/− and the
quantities and nutrition rescale. The planner shows a 7-day grid; "Auto-fill"
picks dinners, "Make grocery list" builds the shopping list minus what you
own. On the grocery page you tick things off, and "Done shopping" moves the
ticked items into your pantry.

**Code tour**
- `frontend/src/pages/Recipes.js` – `useEffect` with a `cancelled` flag so a
  slow response can't overwrite a newer search.
- `RecipeDetail.js` – servings stepper stores `servings` in state; the effect
  refetches `/recipes/:id?servings=N`, so the server owns the maths.
- `MealPlan.js` – `useCallback` + `useEffect` to load a week; week navigation
  just shifts `start` by ±7 days.
- `Grocery.js` – *optimistic update*: the tick flips instantly, the PATCH goes
  in the background, and the list reloads to roll back if it fails.
- `Waste.js`, `App.js` (routes), `Home.js` (menu), `App.css`.
- `Features.test.js` – 5 Jest tests using a small fake `fetch` router.

**AI-assisted?** Yes – written with Claude's help; 9 Jest tests + production
build pass.

---

## Push 2 — Backend for recipes, planner, grocery list, waste tracker

**Human note.** This push is all API – no screens yet (those are next). The
backend now knows 33 starter recipes (stored in the database, with nutrition
per serving) and can: search them by name/ingredient/diet, rank them by how
much of each you already have (with a bonus for using food that's about to
expire), rescale to any number of servings, fill a 7-day dinner plan, and turn
the plan into a shopping list that leaves out what's already in your pantry.
Ticking items off and "checkout" moves them into the pantry. Deleting a pantry
item now also records whether it was *used* or *wasted* (expired) for the
waste tracker.

**Code tour**
- `backend/recipes.py` – the interesting logic, all pure functions:
  `names_match` (word-subset matching, plural-tolerant), `to_base` (unit
  conversion to g / ml / count), `analyse_recipe` (have / partial / missing
  per ingredient + coverage score), `consume` (draws down a pretend pantry so
  a week is treated as one shopping trip), `aggregate_missing` (sums across
  recipes).
- `backend/recipes_data.py` – the 33 seed recipes.
- `backend/app.py` – new tables (`recipes`, `meal_plan`, `grocery_items`,
  `food_log`) and routes under `/api/recipes`, `/api/meal-plan`,
  `/api/grocery`, `/api/waste/summary`. Ingredients/nutrition are stored as
  JSON text in one column because they're always read together with the recipe.
- `backend/test_recipes.py` + `test_app.py` – 7 unit + 13 API tests.

**Design choice worth knowing:** the "auto-fill" planner is a greedy
rule-based heuristic (score = pantry coverage + expiring bonus, no repeats),
not an LLM. It's described that way everywhere on purpose.

**AI-assisted?** Yes – written with Claude's help; all 20 backend tests pass.

---

## Push 1 — Sprint 1a: edit, delete and expiry flags

**Human note.** The pantry page can now do the full add / edit / delete cycle
from the browser (before, edit and delete only existed in the API). Anything
expiring in 3 days or less – or already expired – gets a coloured badge, and a
yellow "use soon" banner appears at the top of the page. The backend also now
refuses bad data (blank names, negative quantities, made-up dates) and returns
a proper 404 when you edit or delete something that no longer exists.

**Try it:** add "Yoghurt" expiring tomorrow → banner + amber badge. Click
Edit, change the quantity, Save. Click Delete.

**Code tour**
- `backend/app.py` – Pydantic `Field(min_length, ge=0)` and a `field_validator`
  on `expires_at` do the validation. `cursor.rowcount == 0` after UPDATE/DELETE
  means "no such id" → `HTTPException(404)`. `DB_PATH` can be overridden by the
  `EATINEATOUT_DB` env var.
- `backend/conftest.py` – pytest runs this first; it sets `EATINEATOUT_DB` to a
  temp file so tests never touch the real database.
- `backend/test_app.py` – CRUD round trip, 404s, 422 validation, expiring-soon.
- `frontend/src/lib/api.js` – one `api()` helper wrapping `fetch` (JSON in/out,
  readable error messages from FastAPI's `{"detail": ...}`).
- `frontend/src/lib/expiry.js` – pure date maths (`daysUntil`, `expiryStatus`);
  unit-tested in `expiry.test.js`.
- `frontend/src/pages/Pantry.js` – `editingId` state decides whether the form
  POSTs (add) or PUTs (edit). The expiring banner is just `items.filter(...)`.

**AI-assisted?** Yes – all of the above was written with Claude's help and
reviewed/run locally (6 pytest tests, 4 Jest tests passing).
