import httpx
from fastapi.testclient import TestClient

from app.main import app
from app.supabase import get_http_client

client = TestClient(app)
USER_ID = "7b0e9e9d-88f2-4d72-a4e5-cae3b2e9f50c"
CATEGORY_ID = "1b20f59e-4936-4b14-8a75-f1fd3dd03d8a"
SUBMISSION_ID = "a71a6f44-cf2a-42ec-b9ca-f1f2e5a0d3ef"
ONION = "6tlgxclkojrl64d3bkgzqu5not2oiabk35ote4wjkwrvvjpsgx7yulad.onion"


def configure(monkeypatch, handler):
    monkeypatch.setenv("SUPABASE_URL", "https://konam-test.supabase.co")
    monkeypatch.setenv("SUPABASE_ANON_KEY", "test-anon-key")

    async def override_client():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as mock:
            yield mock

    app.dependency_overrides[get_http_client] = override_client


def teardown():
    app.dependency_overrides.clear()


def test_health_returns_minimal_status():
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
    assert "database" not in response.json()
    assert "secret" not in response.json()


def test_submission_requires_bearer_token(monkeypatch):
    monkeypatch.setenv("SUPABASE_URL", "https://konam-test.supabase.co")
    monkeypatch.setenv("SUPABASE_ANON_KEY", "test-anon-key")
    response = client.post("/api/v1/submissions", json={})
    assert response.status_code == 401


def test_create_submission_uses_verified_user_and_never_accepts_client_role(monkeypatch):
    def handler(request):
        if request.url.path == "/auth/v1/user":
            assert request.headers["authorization"] == "Bearer valid-user-token"
            return httpx.Response(200, json={"id": USER_ID, "email": "private@example.test"})
        assert request.url.path == "/rest/v1/submissions"
        import json
        body = json.loads(request.content)
        assert body["submitter_id"] == USER_ID
        assert "status" not in body  # database default prevents client/API status assignment
        assert "role" not in body
        assert request.headers["authorization"] == "Bearer valid-user-token"
        return httpx.Response(201, json=[{
            "id": SUBMISSION_ID,
            "proposed_name": "Test service",
            "proposed_onion_address": ONION,
            "proposed_description": "A directory test entry",
            "category_id": CATEGORY_ID,
            "status": "PENDING_REVIEW",
            "created_at": "2026-12-07T00:00:00Z",
        }])

    configure(monkeypatch, handler)
    try:
        response = client.post(
            "/api/v1/submissions",
            headers={"Authorization": "Bearer valid-user-token"},
            json={
                "name": "Test service",
                "onion_address": ONION,
                "description": "A directory test entry",
                "category_id": CATEGORY_ID,
                "role": "administrator",
            },
        )
        assert response.status_code == 422  # extra client-controlled role is rejected
        response = client.post(
            "/api/v1/submissions",
            headers={"Authorization": "Bearer valid-user-token"},
            json={
                "name": "Test service",
                "onion_address": ONION,
                "description": "A directory test entry",
                "category_id": CATEGORY_ID,
            },
        )
        assert response.status_code == 201
        assert response.json()["status"] == "PENDING_REVIEW"
        assert "email" not in response.json()
    finally:
        teardown()


def test_expired_or_invalid_token_is_rejected(monkeypatch):
    def handler(request):
        return httpx.Response(401, json={"message": "invalid token"})

    configure(monkeypatch, handler)
    try:
        response = client.get(
            "/api/v1/submissions/mine",
            headers={"Authorization": "Bearer expired-token"},
        )
        assert response.status_code == 401
    finally:
        teardown()


def test_list_my_submissions_uses_verified_identity_and_safe_projection(monkeypatch):
    def handler(request):
        if request.url.path == "/auth/v1/user":
            return httpx.Response(200, json={"id": USER_ID})
        assert request.url.path == "/rest/v1/submissions"
        assert request.url.params.get("submitter_id") == f"eq.{USER_ID}"
        assert request.url.params.get("limit") == "100"
        return httpx.Response(200, json=[{
            "id": SUBMISSION_ID,
            "proposed_name": "My service",
            "proposed_onion_address": ONION,
            "proposed_description": "My submission",
            "category_id": CATEGORY_ID,
            "status": "PENDING_REVIEW",
            "created_at": "2026-12-07T00:00:00Z",
        }])

    configure(monkeypatch, handler)
    try:
        response = client.get(
            "/api/v1/submissions/mine",
            headers={"Authorization": "Bearer valid-user-token"},
        )
        assert response.status_code == 200
        assert len(response.json()) == 1
        assert "moderator_reason" not in response.json()[0]
    finally:
        teardown()
