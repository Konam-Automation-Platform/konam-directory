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
        assert "status" not in body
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
        assert response.status_code == 422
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


def test_submitter_is_denied_moderation_queue_even_if_authenticated(monkeypatch):
    def handler(request):
        if request.url.path == "/auth/v1/user":
            return httpx.Response(200, json={"id": USER_ID})
        assert request.url.path == "/rest/v1/profiles"
        assert request.url.params.get("id") == f"eq.{USER_ID}"
        return httpx.Response(200, json=[{"role": "submitter"}])

    configure(monkeypatch, handler)
    try:
        response = client.get(
            "/api/v1/moderation/submissions",
            headers={"Authorization": "Bearer ordinary-user-token"},
        )
        assert response.status_code == 403
    finally:
        teardown()


def test_moderator_queue_and_decision_use_live_role_and_atomic_rpc(monkeypatch):
    seen = {"queue": False, "rpc": False}

    def handler(request):
        if request.url.path == "/auth/v1/user":
            return httpx.Response(200, json={"id": USER_ID})
        if request.url.path == "/rest/v1/profiles":
            return httpx.Response(200, json=[{"role": "moderator"}])
        if request.url.path == "/rest/v1/submissions":
            seen["queue"] = True
            assert request.url.params.get("status") == "eq.PENDING_REVIEW"
            return httpx.Response(200, json=[{
                "id": SUBMISSION_ID,
                "proposed_name": "Pending service",
                "proposed_onion_address": ONION,
                "proposed_description": "Pending description",
                "category_id": CATEGORY_ID,
                "evidence_reference": "https://evidence.example.test/reference",
                "status": "PENDING_REVIEW",
                "created_at": "2026-12-07T00:00:00Z",
            }])
        if request.url.path == "/rest/v1/rpc/moderate_submission":
            import json
            body = json.loads(request.content)
            assert body == {
                "p_submission_id": SUBMISSION_ID,
                "p_decision": "APPROVED",
                "p_reason": "Evidence reviewed and accepted",
            }
            assert request.headers["authorization"] == "Bearer moderator-token"
            seen["rpc"] = True
            return httpx.Response(200, json=[{
                "id": SUBMISSION_ID,
                "proposed_name": "Pending service",
                "proposed_onion_address": ONION,
                "status": "APPROVED",
                "moderator_reason": "Evidence reviewed and accepted",
                "decided_at": "2026-12-07T01:00:00Z",
            }])
        raise AssertionError(f"Unexpected request: {request.url}")

    configure(monkeypatch, handler)
    try:
        headers = {"Authorization": "Bearer moderator-token"}
        queue = client.get("/api/v1/moderation/submissions", headers=headers)
        assert queue.status_code == 200
        assert queue.json()[0]["evidence_reference"] == "https://evidence.example.test/reference"
        decision = client.post(
            f"/api/v1/moderation/submissions/{SUBMISSION_ID}/decision",
            headers=headers,
            json={"decision": "APPROVED", "reason": "Evidence reviewed and accepted"},
        )
        assert decision.status_code == 200
        assert decision.json()["status"] == "APPROVED"
        assert seen == {"queue": True, "rpc": True}
    finally:
        teardown()


def test_moderation_decision_requires_reason_and_rejects_extra_fields(monkeypatch):
    def handler(request):
        if request.url.path == "/auth/v1/user":
            return httpx.Response(200, json={"id": USER_ID})
        if request.url.path == "/rest/v1/profiles":
            return httpx.Response(200, json=[{"role": "moderator"}])
        raise AssertionError(f"Unexpected request: {request.url}")

    configure(monkeypatch, handler)
    try:
        response = client.post(
            f"/api/v1/moderation/submissions/{SUBMISSION_ID}/decision",
            headers={"Authorization": "Bearer moderator-token"},
            json={"decision": "APPROVED", "reason": "ok", "moderator_id": USER_ID},
        )
        assert response.status_code == 422
    finally:
        teardown()
