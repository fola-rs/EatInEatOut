# EatInEatOut — Diet Assistant with AI Image Processing

Start from the food you already have: **log your pantry → find recipes → plan
your week → buy only what's missing.**

| Area | What it does |
|---|---|
| Pantry | Add / edit / delete food, expiry badges, "use soon" banner (≤ 3 days) |
| Recipes | 33 bundled recipes; search by name or ingredient; dietary filters; suggestions ranked by pantry coverage (bonus for using expiring food) |
| Recipe page | Adjustable servings, scaled quantities, per-serving and total nutrition, have/missing per ingredient |
| Meal plan | 7-day grid, rule-based "auto-fill dinners" |
| Grocery list | Generated from the plan **minus what you own**; tick items in the shop; "done shopping" moves them to the pantry |
| Photograph food | finds every food in the photo (52 kinds) → confirm → add to pantry |
| Waste tracker | Deleting a pantry item logs *used* vs *wasted* (expired) |

## Stack
React 18 (hooks, react-router) · FastAPI + Pydantic · SQLite · PyTorch (ConvNeXt transfer learning) · pytest + Jest · GitHub Actions

## Run it

```bash
# 1. backend  (http://localhost:5000, interactive API docs at /docs)
cd backend
python -m venv .venv && .venv\Scripts\activate      # source .venv/bin/activate on Mac/Linux
pip install -r requirements.txt
uvicorn app:app --reload --port 5000

# 2. frontend  (http://localhost:3000)
cd frontend
npm install
npm start
```

Tip for a demo: on the Pantry page add a few staples (eggs, cheese, rice, tomato…)
with one item expiring tomorrow, then visit **Find Recipes**.

### Photo recognition (optional, needs PyTorch)
```bash
pip install -r backend/requirements-ml.txt     # CPU build of torch is fine
```
`backend/ml/food_locator.pt` finds each item and `backend/ml/food_classifier.pt` names it. Without PyTorch the rest of the app works and
the scan page explains the model is unavailable.

To retrain the naming model, open `backend/ml/train_food_model_colab.ipynb` in
[Google Colab](https://colab.research.google.com) and choose **Runtime > Run all**. The photos
(VegFru, Open Images and the first fruit and vegetable set) load on Google's computer, so nothing
large is downloaded. Results are written to `backend/ml/food_classifier_metrics.json` and shown on the scan page.

## Tests
```bash
cd backend  && pytest -q            # API + matching-logic tests
cd frontend && npm test -- --watchAll=false
```
CI (`.github/workflows/ci.yml`) runs both suites on every push to `dev`.

## Docs
- `docs/CHANGES.md` — per-push change log with plain-English notes and a code tour
- `docs/*.md` — background notes on Python, React, pytest, YAML/Actions
