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
    monkeypatch.setenv("DIRECTORY_SUBMISSIONS_ENABLED", "true")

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


def test_public_categories_use_active_public_view_and_safe_projection(monkeypatch):
    def handler(request):
        assert request.url.path == "/rest/v1/public_categories"
        assert request.url.params.get("select") == "id,slug,name,description"
        assert request.headers["apikey"] == "test-anon-key"
        assert "authorization" not in request.headers
        return httpx.Response(200, json=[{
            "id": CATEGORY_ID,
            "slug": "privacy-security",
            "name": "Privacy & security",
            "description": "Privacy resources",
        }])

    configure(monkeypatch, handler)
    try:
        response = client.get("/api/v1/categories")
        assert response.status_code == 200
        assert response.json()[0]["slug"] == "privacy-security"
        assert "is_active" not in response.json()[0]
    finally:
        teardown()


def test_public_listing_search_filter_sort_and_pagination_are_bounded(monkeypatch):
    seen = {}

    def handler(request):
        assert request.url.path == "/rest/v1/public_listings"
        seen.update(dict(request.url.params))
        assert request.headers["prefer"] == "count=exact"
        assert request.headers["apikey"] == "test-anon-key"
        return httpx.Response(
            200,
            headers={"Content-Range": "20-39/43"},
            json=[{
                "id": SUBMISSION_ID,
                "name": "Privacy resource",
                "onion_address": ONION,
                "description": "A reviewed resource",
                "category": "privacy-security",
                "authenticity_status": "UNVERIFIED",
                "availability_status": "UNKNOWN",
                "risk_status": "NO_KNOWN_CONCERNS_REPORTED",
                "reviewed_at": "2026-12-07T00:00:00Z",
                "last_checked_at": None,
            }],
        )

    configure(monkeypatch, handler)
    try:
        response = client.get(
            "/api/v1/listings",
            params={
                "page": 2,
                "page_size": 20,
                "category": "privacy-security",
                "q": "privacy (tools), safe",
                "sort": "name_asc",
            },
        )
        assert response.status_code == 200
        body = response.json()
        assert body["total"] == 43
        assert body["page"] == 2
        assert body["total_pages"] == 3
        assert len(body["items"]) == 1
        assert "evidence_reference" not in body["items"][0]
        assert "moderator_reason" not in body["items"][0]
        assert "identity" in body["items"][0]["authenticity_explanation"].lower()
        assert "safety" in body["items"][0]["availability_explanation"].lower()
        assert "risk-free" in body["items"][0]["risk_explanation"].lower()
        assert seen["category"] == "eq.privacy-security"
        assert seen["order"] == "name.asc"
        assert seen["limit"] == "20"
        assert seen["offset"] == "20"
        assert "privacy tools safe" in seen["or"]
    finally:
        teardown()


def test_public_listing_rejects_invalid_filters_and_private_fields(monkeypatch):
    configure(monkeypatch, lambda request: httpx.Response(200, json=[]))
    try:
        assert client.get("/api/v1/listings", params={"sort": "submitter_id"}).status_code == 422
        assert client.get("/api/v1/listings", params={"page_size": 500}).status_code == 422
    finally:
        teardown()

    def private_response(request):
        return httpx.Response(200, json=[{
            "id": SUBMISSION_ID,
            "name": "Private leak",
            "onion_address": ONION,
            "description": "Not public",
            "category": "privacy-security",
            "authenticity_status": "UNVERIFIED",
            "availability_status": "UNKNOWN",
            "risk_status": "NO_KNOWN_CONCERNS_REPORTED",
            "reviewed_at": None,
            "last_checked_at": None,
            "evidence_reference": "private",
        }])

    configure(monkeypatch, private_response)
    try:
        response = client.get("/api/v1/listings")
        assert response.status_code == 502
    finally:
        teardown()


def test_submission_requires_bearer_token(monkeypatch):
    monkeypatch.setenv("SUPABASE_URL", "https://konam-test.supabase.co")
    monkeypatch.setenv("SUPABASE_ANON_KEY", "test-anon-key")
    monkeypatch.setenv("DIRECTORY_SUBMISSIONS_ENABLED", "true")
    response = client.post("/api/v1/submissions", json={})
    assert response.status_code == 401


def test_create_submission_uses_verified_user_and_never_accepts_client_role(monkeypatch):
    def handler(request):
        if request.url.path == "/auth/v1/user":
            assert request.headers["authorization"] == "Bearer valid-user-token"
            return httpx.Response(200, json={"id": USER_ID, "email": "private@example.test"})
        assert request.url.path == "/rest/v1/rpc/submit_directory_resource"
        import json
        body = json.loads(request.content)
        assert body["p_name"] == "Test service"
        assert body["p_onion_address"] == ONION
        assert body["p_category_id"] == CATEGORY_ID
        assert "p_submitter_id" not in body
        assert "p_status" not in body
        assert request.headers["authorization"] == "Bearer valid-user-token"
        return httpx.Response(200, json=[{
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


def test_public_listing_detail_returns_only_allowlisted_record(monkeypatch):
    def handler(request):
        assert request.url.path == "/rest/v1/public_listings"
        assert request.url.params.get("id") == f"eq.{SUBMISSION_ID}"
        assert request.url.params.get("limit") == "1"
        assert "authorization" not in request.headers
        return httpx.Response(200, json=[{
            "id": SUBMISSION_ID,
            "name": "Public privacy resource",
            "onion_address": ONION,
            "description": "A public listing detail",
            "category": "privacy-security",
            "authenticity_status": "UNVERIFIED",
            "availability_status": "UNKNOWN",
            "risk_status": "NO_KNOWN_CONCERNS_REPORTED",
            "reviewed_at": None,
            "last_checked_at": None,
        }])

    configure(monkeypatch, handler)
    try:
        response = client.get(f"/api/v1/listings/{SUBMISSION_ID}")
        assert response.status_code == 200
        assert response.json()["name"] == "Public privacy resource"
        assert "evidence_reference" not in response.json()
        assert "moderator_reason" not in response.json()
        assert "submitter_id" not in response.json()
    finally:
        teardown()


def test_public_listing_detail_hides_unpublished_or_unknown_ids(monkeypatch):
    configure(monkeypatch, lambda request: httpx.Response(200, json=[]))
    try:
        response = client.get(f"/api/v1/listings/{SUBMISSION_ID}")
        assert response.status_code == 404
    finally:
        teardown()


def test_public_listing_detail_rejects_invalid_uuid(monkeypatch):
    configure(monkeypatch, lambda request: httpx.Response(200, json=[]))
    try:
        response = client.get("/api/v1/listings/not-a-uuid")
        assert response.status_code == 422
    finally:
        teardown()



def test_submission_rpc_maps_duplicate_and_rate_limit_errors(monkeypatch):
    from app.main import create_submission
    from app.schemas import SubmissionCreate
    from app.supabase import CurrentUser, SupabaseSettings

    class FakeResponse:
        def __init__(self, status_code):
            self.status_code = status_code

    class FakeClient:
        def __init__(self, status_code):
            self.status_code = status_code

        async def post(self, *args, **kwargs):
            return FakeResponse(self.status_code)

    import asyncio
    payload = SubmissionCreate(
        name="Test service",
        onion_address=ONION,
        description="A directory test entry",
        category_id=CATEGORY_ID,
    )
    for remote_status, expected_status in ((409, 409), (429, 429)):
        try:
            asyncio.run(create_submission(
                payload=payload,
                authorization="Bearer valid-user-token",
                user=CurrentUser(id=USER_ID),
                settings=SupabaseSettings(url="https://konam-test.supabase.co", anon_key="test-anon-key"),
                client=FakeClient(remote_status),
            ))
        except Exception as exc:
            assert getattr(exc, "status_code", None) == expected_status
        else:
            raise AssertionError("Expected submission error")


def test_submission_workspace_routes_are_closed_when_feature_flag_is_off(monkeypatch):
    monkeypatch.setenv("DIRECTORY_SUBMISSIONS_ENABLED", "false")
    payload = {
        "name": "Disabled test service",
        "onion_address": ONION,
        "description": "Must not be accepted while disabled",
        "category_id": CATEGORY_ID,
    }
    headers = {"Authorization": "Bearer not-used"}
    responses = [
        client.post("/api/v1/submissions", json=payload),
        client.get("/api/v1/submissions/mine"),
        client.get("/api/v1/moderation/submissions"),
        client.post(
            f"/api/v1/moderation/submissions/{SUBMISSION_ID}/decision",
            json={"decision": "APPROVED", "reason": "Disabled test"},
        ),
    ]
    assert [response.status_code for response in responses] == [404, 404, 404, 404]



def test_moderator_verification_endpoint_records_evidence_and_reviewer(monkeypatch):
    def handler(request):
        if request.url.path == "/auth/v1/user":
            return httpx.Response(200, json={"id": USER_ID})
        if request.url.path == "/rest/v1/profiles":
            return httpx.Response(200, json=[{"role": "moderator"}])
        assert request.url.path == "/rest/v1/rpc/record_listing_verification"
        import json
        body = json.loads(request.content)
        assert body["p_listing_id"] == SUBMISSION_ID
        assert body["p_outcome"] == "DISPUTED"
        assert body["p_evidence_summary"].startswith("Conflicting")
        return httpx.Response(200, json=[{
            "id": SUBMISSION_ID,
            "listing_id": SUBMISSION_ID,
            "outcome": "DISPUTED",
            "reviewer_id": USER_ID,
            "reviewed_at": "2026-12-11T00:00:00Z",
            "next_review_at": None,
            "evidence_summary": "Conflicting official references need investigation.",
            "evidence_reference": None,
        }])

    configure(monkeypatch, handler)
    try:
        response = client.post(
            f"/api/v1/moderation/listings/{SUBMISSION_ID}/verification",
            headers={"Authorization": "Bearer moderator-token"},
            json={
                "outcome": "DISPUTED",
                "evidence_summary": "Conflicting official references need investigation.",
            },
        )
        assert response.status_code == 200
        assert response.json()["outcome"] == "DISPUTED"
        assert response.json()["reviewer_id"] == USER_ID
    finally:
        teardown()


def test_authenticated_user_can_submit_private_risk_report_without_public_identity(monkeypatch):
    def handler(request):
        if request.url.path == "/auth/v1/user":
            return httpx.Response(200, json={"id": USER_ID})
        assert request.url.path == "/rest/v1/rpc/submit_risk_report"
        import json
        body = json.loads(request.content)
        assert body == {
            "p_listing_id": SUBMISSION_ID,
            "p_reason_code": "impersonation",
            "p_description": "The listing appears to impersonate an official organization.",
        }
        return httpx.Response(200, json=[{
            "id": SUBMISSION_ID,
            "status": "NEW",
            "created_at": "2026-12-11T00:00:00Z",
        }])

    configure(monkeypatch, handler)
    try:
        response = client.post(
            f"/api/v1/listings/{SUBMISSION_ID}/reports",
            headers={"Authorization": "Bearer reporter-token"},
            json={
                "reason_code": "impersonation",
                "description": "The listing appears to impersonate an official organization.",
            },
        )
        assert response.status_code == 201
        assert response.json()["status"] == "NEW"
        assert "reporter_id" not in response.json()
        assert "description" not in response.json()
    finally:
        teardown()



def test_risk_report_rate_limit_is_returned_as_http_429():
    import asyncio
    from fastapi import HTTPException
    from app.main import submit_risk_report
    from app.schemas import RiskReportCreate
    from app.supabase import CurrentUser, SupabaseSettings

    class FakeResponse:
        status_code = 429

    class FakeClient:
        async def post(self, *args, **kwargs):
            return FakeResponse()

    try:
        asyncio.run(submit_risk_report(
            listing_id=SUBMISSION_ID,
            payload=RiskReportCreate(
                reason_code="impersonation",
                description="The listing appears to impersonate an official organization.",
            ),
            authorization="Bearer reporter-token",
            user=CurrentUser(id=USER_ID),
            settings=SupabaseSettings(url="https://konam-test.supabase.co", anon_key="test-anon-key"),
            client=FakeClient(),
        ))
    except HTTPException as exc:
        assert exc.status_code == 429
    else:
        raise AssertionError("Expected rate-limit response")

def test_moderator_availability_endpoint_does_not_accept_authenticity_fields(monkeypatch):
    def handler(request):
        if request.url.path == "/auth/v1/user":
            return httpx.Response(200, json={"id": USER_ID})
        if request.url.path == "/rest/v1/profiles":
            return httpx.Response(200, json=[{"role": "moderator"}])
        assert request.url.path == "/rest/v1/rpc/record_availability_check"
        import json
        body = json.loads(request.content)
        assert body == {
            "p_listing_id": SUBMISSION_ID,
            "p_outcome": "CHECK_FAILED",
            "p_observation": "Manual check could not complete.",
        }
        return httpx.Response(200, json=[{
            "id": SUBMISSION_ID,
            "listing_id": SUBMISSION_ID,
            "outcome": "CHECK_FAILED",
            "checked_at": "2026-12-11T00:00:00Z",
            "observation": "Manual check could not complete.",
        }])

    configure(monkeypatch, handler)
    try:
        response = client.post(
            f"/api/v1/moderation/listings/{SUBMISSION_ID}/availability",
            headers={"Authorization": "Bearer moderator-token"},
            json={
                "outcome": "CHECK_FAILED",
                "observation": "Manual check could not complete.",
                "authenticity_status": "VERIFIED",
            },
        )
        assert response.status_code == 422
        response = client.post(
            f"/api/v1/moderation/listings/{SUBMISSION_ID}/availability",
            headers={"Authorization": "Bearer moderator-token"},
            json={
                "outcome": "CHECK_FAILED",
                "observation": "Manual check could not complete.",
            },
        )
        assert response.status_code == 200
        assert response.json()["outcome"] == "CHECK_FAILED"
    finally:
        teardown()
