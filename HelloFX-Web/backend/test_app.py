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
