from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_returns_minimal_status():
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
    assert "database" not in response.json()
    assert "secret" not in response.json()
