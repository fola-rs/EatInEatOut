# Change log & code walkthrough

Every push to `dev` gets an entry here. Each entry has:
- **Human note** – plain-English: what changed, why, what to try in the app.
- **Code tour** – which files, and how the important parts work.
- **AI-assisted?** – honest label for which parts were written with AI help,
  so you can explain them confidently in an interview.

Newest first.

## Push 7 — Renamed files and folders to say what they are

**Human note.** No behaviour changed. Names that came from the old JavaFX
project or that said nothing ("vision", "Features", "head.pt") now describe
the file. Older entries below still use the *old* names, because that is what
the code was called when they were written. Use this table to translate.

| Old | New |
|---|---|
| `HelloFX-Web/backend/`, `HelloFX-Web/frontend/` | `backend/`, `frontend/` (moved up to the repo root) |
| `HelloFX-Web/README.md`, `.gitignore` | `README.md`, `.gitignore` at the root |
| `backend/recipes.py` | `backend/recipe_matching.py` |
| `backend/recipes_data.py` | `backend/seed_recipes.py` |
| `backend/vision.py` | `backend/food_vision.py` |
| `backend/test_app.py` | `backend/test_api.py` |
| `backend/test_recipes.py` | `backend/test_recipe_matching.py` |
| `ml/food_model.pt` | `ml/food_classifier.pt` |
| `ml/item_finder.pt` | `ml/food_locator.pt` |
| `ml/metrics.json` | `ml/food_classifier_metrics.json` |
| `ml/EatInEatOut_food_model.ipynb` | `ml/train_food_model_colab.ipynb` |
| `ml/train.py`, `ml/head.pt` (first, unused model) | `ml/legacy_resnet18_trainer.py`, `ml/legacy_resnet18_36class.pt` |
| `pages/Home.js` | `pages/HomePage.js` |
| `pages/CreateList.js`, `LoadList.js` | `pages/CreateNoteList.js`, `SavedNoteLists.js` |
| `pages/Recipes.js` | `pages/RecipeSearch.js` |
| `pages/Grocery.js` | `pages/GroceryList.js` |
| `pages/Scan.js` | `pages/ScanFood.js` |
| `pages/Waste.js` | `pages/WasteTracker.js` |
| `pages/Features.test.js` | `pages/NewPages.test.js` |

Kept on purpose: `app.py` (the `uvicorn app:app` command stays the same),
`conftest.py` (pytest requires that name), and the URLs such as
`/api/vision/scan` (renaming URLs would be a behaviour change).

**What this means for you:** the start commands are now
`cd backend` then `.venv\Scripts\python -m uvicorn app:app --port 5000`, and
`cd frontend` then `npm start`.

**AI-assisted?** Yes – done with Claude's help using `git mv`, so file history follows the renames.

---

## Push 6 — Finds several foods in one photo, with a stronger model

**Human note.** "Photograph Food" now finds every food in a photo, draws a box
round each one, and adds them all to the pantry together. It knows 52 foods.

**Try it:** photograph a worktop or fridge shelf with a few loose fruit and veg.

*Several foods in one photo.* Tested on 120 real phone photos of a home kitchen
(fridge, worktop, table, shopping bag, chopping board) with 2 to 9 items each.
Half were used to tune it. On the other 60 it listed 257 of the 265 foods (97%)
and added 7 that weren't there. All 120 are one kitchen and 14 kinds of fruit
and veg, so expect a little less elsewhere.

*One food in a photo.* Same 562 photos for both models:

| Model | Right first time | In its top 5 |
|---|---|---|
| First model (ResNet-18) | 88.3% | 96.4% |
| This one | **95.9%** | **99.5%** |

Those are the original 623 test photos minus 61 near-copies of training photos.
Capsicum/bell pepper, sweetcorn/corn and jalapeno/chilli are merged, because the
first model was marked wrong for what is one food in a pantry. That is why it
scores 88.3% here and not the 84.9% in Push 5. On 1,422 held-out photos from
VegFru and Open Images the new one gets 98.1%, but treat that as a best case:
the pretrained model may have seen some of them already.

**Where the gain came from.** Nearly all of it is the stronger pretrained model
(ConvNeXt-Tiny, frozen). On validation photos one plain layer on top gets 97.4%,
and the two-layer network with dropout, L2, early stopping and five networks
voting gets 97.5%.

**Code tour**
- `vision.py` – `_find()` runs the item finder (D-FINE, pretrained, used as it
  comes). `_name()` runs our own model on each cut-out. `scan()` mixes the two
  opinions, drops boxes that overlap, and groups the result ("onion x 2").
  Sideways phone photos are now turned the right way up.
- `app.py` – new `POST /api/vision/scan`. `/api/vision/classify` still works.
- `Scan.js` – boxes are positioned in % so they line up at any size. Foods under
  50% sure start unticked. Names and amounts can be edited before saving.
- `ml/EatInEatOut_food_model.ipynb` – the training run, made for Google Colab.
  Each step names its NNTI lecture slide, and one step works out backpropagation
  by hand and checks it against PyTorch.
- `ml/food_model.pt` (60 MB) and `ml/item_finder.pt` (43 MB).
- `requirements-ml.txt` gained `timm` and `transformers`.
- `ml/train.py` and `ml/head.pt` are the first model. The app no longer uses them.

**Limits.** It only finds food it can see: it can't read packets or cartons. Dark
grapes and olives are its most common mix-up. VegFru's terms of use aren't
stated, so check them before charging anyone for the app.

**AI-assisted?** Yes – written and trained with Claude's help; 24 pytest and
10 Jest tests pass.

---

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
