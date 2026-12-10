# Backend tests using FastAPI's in-memory TestClient (no real server needed).
# 'with TestClient(app)' runs the lifespan handler, which creates the tables.

from datetime import date, timedelta

from fastapi.testclient import TestClient
from app import app


def test_get_pantry_returns_list():
    with TestClient(app) as client:
        response = client.get("/api/pantry")
        assert response.status_code == 200
        assert isinstance(response.json(), list)


def test_docs_page_is_served():
    with TestClient(app) as client:
        assert client.get("/docs").status_code == 200


def test_pantry_crud_round_trip():
    with TestClient(app) as client:
        created = client.post("/api/pantry", json={"name": "Milk", "category": "dairy", "quantity": 2, "unit": "l"})
        assert created.status_code == 201
        item_id = created.json()["id"]

        updated = client.put(f"/api/pantry/{item_id}", json={
            "name": "Oat milk", "category": "dairy", "quantity": 1, "unit": "l", "expires_at": None})
        assert updated.status_code == 200
        names = [i["name"] for i in client.get("/api/pantry").json()]
        assert "Oat milk" in names and "Milk" not in names

        assert client.delete(f"/api/pantry/{item_id}").status_code == 200
        assert client.delete(f"/api/pantry/{item_id}").status_code == 404  # already gone


def test_update_missing_item_is_404():
    with TestClient(app) as client:
        r = client.put("/api/pantry/99999", json={
            "name": "x", "category": "other", "quantity": 1, "unit": "", "expires_at": None})
        assert r.status_code == 404


def test_validation_rejects_bad_input():
    with TestClient(app) as client:
        assert client.post("/api/pantry", json={"name": ""}).status_code == 422
        assert client.post("/api/pantry", json={"name": "a", "quantity": -1}).status_code == 422
        assert client.post("/api/pantry", json={"name": "a", "expires_at": "tomorrow"}).status_code == 422


def test_expiring_soon_only_returns_items_within_three_days():
    soon = (date.today() + timedelta(days=2)).isoformat()
    later = (date.today() + timedelta(days=30)).isoformat()
    with TestClient(app) as client:
        client.post("/api/pantry", json={"name": "SoonYoghurt", "expires_at": soon})
        client.post("/api/pantry", json={"name": "LaterRice", "expires_at": later})
        names = [i["name"] for i in client.get("/api/pantry/expiring-soon").json()]
        assert "SoonYoghurt" in names
        assert "LaterRice" not in names


# ── Sprint 1b / 2 / 3 features ───────────────────────────────────────────────

def test_recipe_search_by_name_ingredient_and_diet():
    with TestClient(app) as client:
        assert any("Omelette" in r["name"] for r in client.get("/api/recipes?q=omelette").json())
        # ingredient search: 'prawn' should find the prawn recipe
        assert any("Prawns" in r["name"] for r in client.get("/api/recipes?q=prawn").json())
        vegan = client.get("/api/recipes?diet=vegan").json()
        assert vegan and all("vegan" in r["tags"] for r in vegan)
        assert client.get("/api/recipes?diet=carnivore").status_code == 422


def test_recipe_detail_scales_with_servings():
    with TestClient(app) as client:
        rid = client.get("/api/recipes?q=pancakes").json()[0]["id"]
        base = client.get(f"/api/recipes/{rid}").json()
        double = client.get(f"/api/recipes/{rid}?servings={base['base_servings'] * 2}").json()
        flour = lambda d: next(i["needed"] for i in d["ingredients"] if i["name"] == "flour")
        assert flour(double) == flour(base) * 2
        assert double["nutrition"]["total"]["calories"] == base["nutrition"]["total"]["calories"] * 2
        assert client.get("/api/recipes/99999").status_code == 404


def test_suggestions_prefer_recipes_the_pantry_covers():
    with TestClient(app) as client:
        for name, qty, unit in [("egg", 6, ""), ("cheese", 200, "g"), ("butter", 100, "g"), ("salt", 10, "tsp")]:
            client.post("/api/pantry", json={"name": name, "quantity": qty, "unit": unit})
        top = client.get("/api/recipes/suggestions").json()[0]
        assert top["coverage"] == 1.0  # e.g. Cheese Omelette is fully covered


def test_meal_plan_and_grocery_list_flow():
    with TestClient(app) as client:
        rid = client.get("/api/recipes?q=prawns").json()[0]["id"]
        start = date.today().isoformat()
        r = client.put("/api/meal-plan", json={"plan_date": start, "meal": "dinner", "recipe_id": rid, "servings": 2})
        assert r.status_code == 200
        plan = client.get(f"/api/meal-plan?start={start}").json()
        assert len(plan["days"]) == 7 and "dinner" in plan["days"][0]["meals"]
        assert client.put("/api/meal-plan", json={"plan_date": start, "meal": "brunch", "recipe_id": rid}).status_code == 422

        gen = client.post(f"/api/grocery/generate?start={start}")
        assert gen.status_code == 201 and gen.json()["added"] > 0
        items = client.get("/api/grocery").json()
        assert any(i["name"] == "prawns" for i in items)   # not in the pantry -> must buy

        # tick everything, then check out -> items land in the pantry
        for i in items:
            assert client.patch(f"/api/grocery/{i['id']}", json={"checked": True}).status_code == 200
        assert client.post("/api/grocery/checkout").json()["moved_to_pantry"] == len(items)
        assert client.get("/api/grocery").json() == []
        assert "prawns" in [p["name"] for p in client.get("/api/pantry").json()]


def test_grocery_leaves_out_what_you_already_own():
    with TestClient(app) as client:
        client.post("/api/pantry", json={"name": "garlic", "quantity": 10})
        rid = client.get("/api/recipes?q=cucumber yoghurt").json()[0]["id"]
        start = (date.today() + timedelta(days=30)).isoformat()   # a week no other test uses
        client.put("/api/meal-plan", json={"plan_date": start, "meal": "dinner", "recipe_id": rid, "servings": 2})
        names = [i["name"] for i in client.get(f"/api/grocery/preview?start={start}").json()["items"]]
        assert "garlic" not in names   # owned -> left out
        assert "pitta" in names        # not owned -> must buy


def test_auto_fill_fills_dinners_without_repeats():
    with TestClient(app) as client:
        start = (date.today() + timedelta(days=60)).isoformat()
        filled = client.post(f"/api/meal-plan/auto-fill?start={start}").json()["filled"]
        assert len(filled) == 7
        assert len({f["recipe"] for f in filled}) == 7


def test_waste_tracker_logs_used_vs_wasted():
    yesterday = (date.today() - timedelta(days=1)).isoformat()
    with TestClient(app) as client:
        before = client.get("/api/waste/summary").json()
        old = client.post("/api/pantry", json={"name": "OldLettuce", "expires_at": yesterday}).json()["id"]
        fresh = client.post("/api/pantry", json={"name": "FreshPear"}).json()["id"]
        client.delete(f"/api/pantry/{old}")
        client.delete(f"/api/pantry/{fresh}")
        after = client.get("/api/waste/summary").json()
        assert after["wasted"] == before["wasted"] + 1
        assert after["used"] == before["used"] + 1


def test_vision_endpoint_degrades_gracefully_without_a_model(monkeypatch):
    # Simulate "torch/model not available" so this test passes in CI as well as locally.
    import food_vision as vision

    def boom(*a, **k):
        raise vision.VisionUnavailable("no model")
    monkeypatch.setattr(vision, "_load", boom)
    monkeypatch.setattr(vision, "classify", boom)
    with TestClient(app) as client:
        assert client.get("/api/vision/info").json()["available"] is False
        r = client.post("/api/vision/classify", files={"file": ("x.jpg", b"not an image", "image/jpeg")})
        assert r.status_code == 503


def test_scan_endpoint_degrades_gracefully_without_a_model(monkeypatch):
    import food_vision as vision

    def boom(*a, **k):
        raise vision.VisionUnavailable("no model")
    monkeypatch.setattr(vision, "scan", boom)
    with TestClient(app) as client:
        r = client.post("/api/vision/scan", files={"file": ("x.jpg", b"not an image", "image/jpeg")})
        assert r.status_code == 503


def test_scan_endpoint_returns_every_food_found(monkeypatch):
    import food_vision as vision
    found = [{"label": "apple", "count": 2, "confidence": 0.9, "alternatives": ["pear"],
              "boxes": [[0, 0, 0.2, 0.2], [0.5, 0.5, 0.2, 0.2]]},
             {"label": "carrot", "count": 1, "confidence": 0.8, "alternatives": [], "boxes": [[0.3, 0.3, 0.1, 0.1]]}]
    monkeypatch.setattr(vision, "scan", lambda data: found)
    with TestClient(app) as client:
        r = client.post("/api/vision/scan", files={"file": ("x.jpg", b"photo", "image/jpeg")})
        assert r.status_code == 200
        assert [i["label"] for i in r.json()["items"]] == ["apple", "carrot"]


def test_overlapping_boxes():
    import food_vision as vision
    assert vision._overlap((0, 0, 10, 10), (0, 0, 10, 10)) == 1
    assert vision._overlap((0, 0, 10, 10), (20, 20, 30, 30)) == 0
