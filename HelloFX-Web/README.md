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
| Photograph food | PyTorch classifier (36 fruit & veg types) → confirm → add to pantry |
| Waste tracker | Deleting a pantry item logs *used* vs *wasted* (expired) |

## Stack
React 18 (hooks, react-router) · FastAPI + Pydantic · SQLite · PyTorch (torchvision ResNet-18 transfer learning) · pytest + Jest · GitHub Actions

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
python backend/ml/train.py                      # a few minutes on a laptop CPU
```
Training starts from ImageNet ResNet-18 weights (~45 MB, downloaded once). Without PyTorch the
rest of the app works and the scan page explains the model is unavailable.
Training data goes in `backend/ml/data/*.parquet` (git-ignored; Hugging Face
"fruits and vegetables" dataset, 36 classes). Results are written to
`backend/ml/metrics.json` and shown on the scan page.

## Tests
```bash
cd backend  && pytest -q            # API + matching-logic tests
cd frontend && npm test -- --watchAll=false
```
CI (`.github/workflows/ci.yml`) runs both suites on every push to `dev`.

## Docs
- `../docs/CHANGES.md` — per-push change log with plain-English notes and a code tour
- `../docs/*.md` — background notes on Python, React, pytest, YAML/Actions
