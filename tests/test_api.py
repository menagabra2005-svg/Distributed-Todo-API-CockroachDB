from fastapi.testclient import TestClient
from app.main import app

def test_health():
    # Requires a running CockroachDB cluster.
    with TestClient(app) as client:
        assert client.get("/health").status_code == 200

def test_idempotent_create():
    with TestClient(app) as client:
        headers = {"Idempotency-Key": "pytest-idempotency-001"}
        body = {"title": "same logical request", "description": "test"}
        first = client.post("/tasks", json=body, headers=headers)
        second = client.post("/tasks", json=body, headers=headers)
        assert first.status_code == 201
        assert second.status_code == 201
        assert first.json()["id"] == second.json()["id"]
