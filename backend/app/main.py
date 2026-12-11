import httpx
import os
from typing import Annotated
from uuid import UUID

from fastapi import Depends, FastAPI, Header, HTTPException, status

from .public import router as public_router
from .schemas import (
    ModerationDecisionCreate,
    ModerationDecisionRecord,
    ModeratorSubmission,
    VerificationCreate, VerificationRecord,
    AvailabilityCheckCreate, AvailabilityCheckRecord,
    RiskReportCreate, RiskReportReceipt, ModeratorRiskReport,
    RiskReportTriageCreate, RiskReportTriageRecord,
    SubmissionCreate,
    SubmissionRecord,
)
from .supabase import (
    CurrentUser,
    SupabaseSettings,
    bearer_token,
    get_http_client,
    get_settings,
    require_moderator,
    require_user,
    user_headers,
)

app = FastAPI(
    title="Konam Directory API",
    version="0.4.0",
    description=(
        "Curated directory metadata API. This service does not fetch onion URLs, "
        "proxy visitor traffic, or crawl Tor services."
    ),
)
app.include_router(public_router)


def require_submission_workspace_enabled() -> None:
    """Keep all private submission and moderation routes closed by default."""
    enabled = os.getenv("DIRECTORY_SUBMISSIONS_ENABLED", "false").strip().lower()
    if enabled not in {"1", "true", "yes", "on"}:
        raise HTTPException(status_code=404, detail="Not found")


@app.get("/api/v1/health", tags=["health"])
def health() -> dict[str, str]:
    """Return a minimal health response without infrastructure details."""
    return {"status": "ok"}


@app.post(
    "/api/v1/submissions",
    response_model=SubmissionRecord,
    status_code=status.HTTP_201_CREATED,
    tags=["submissions"],
    dependencies=[Depends(require_submission_workspace_enabled)],
)
async def create_submission(
    payload: SubmissionCreate,
    authorization: Annotated[str | None, Header()] = None,
    user: CurrentUser = Depends(require_user),
    settings: SupabaseSettings = Depends(get_settings),
    client: httpx.AsyncClient = Depends(get_http_client),
) -> SubmissionRecord:
    """Create a pending submission as the authenticated user, never as a client-selected identity."""
    token = bearer_token(authorization)
    try:
        response = await client.post(
            f"{settings.url}/rest/v1/rpc/submit_directory_resource",
            headers=user_headers(settings, token),
            json={
                "p_name": payload.name,
                "p_onion_address": payload.onion_address,
                "p_description": payload.description,
                "p_category_id": str(payload.category_id),
                "p_evidence_reference": payload.evidence_reference,
            },
        )
    except httpx.HTTPError:
        raise HTTPException(status_code=503, detail="Submission service unavailable") from None
    if response.status_code != 200:
        if response.status_code == 401:
            raise HTTPException(status_code=401, detail="Authentication required")
        if response.status_code == 403:
            raise HTTPException(status_code=403, detail="Submission access denied")
        if response.status_code == 409:
            raise HTTPException(status_code=409, detail="This onion address is already listed or awaiting review")
        if response.status_code == 429:
            raise HTTPException(status_code=429, detail="Submission limit reached; try again later")
        if response.status_code in (400, 404, 422):
            raise HTTPException(status_code=422, detail="Submission could not be accepted")
        raise HTTPException(status_code=503, detail="Submission service unavailable")
    try:
        rows = response.json()
        if not isinstance(rows, list) or len(rows) != 1:
            raise ValueError("Unexpected submission response")
        return SubmissionRecord.model_validate(rows[0])
    except (ValueError, TypeError):
        raise HTTPException(status_code=502, detail="Invalid response from submission service") from None


@app.get(
    "/api/v1/submissions/mine",
    response_model=list[SubmissionRecord],
    tags=["submissions"],
    dependencies=[Depends(require_submission_workspace_enabled)],
)
async def list_my_submissions(
    authorization: Annotated[str | None, Header()] = None,
    user: CurrentUser = Depends(require_user),
    settings: SupabaseSettings = Depends(get_settings),
    client: httpx.AsyncClient = Depends(get_http_client),
) -> list[SubmissionRecord]:
    """Return at most 100 own submissions; database RLS remains authoritative."""
    token = bearer_token(authorization)
    try:
        response = await client.get(
            f"{settings.url}/rest/v1/submissions",
            params={
                "select": "id,proposed_name,proposed_onion_address,proposed_description,category_id,status,created_at",
                "submitter_id": f"eq.{user.id}",
                "order": "created_at.desc",
                "limit": "100",
            },
            headers=user_headers(settings, token),
        )
    except httpx.HTTPError:
        raise HTTPException(status_code=503, detail="Submission service unavailable") from None
    if response.status_code != 200:
        raise HTTPException(status_code=503, detail="Submission service unavailable")
    try:
        rows = response.json()
        if not isinstance(rows, list):
            raise ValueError("Unexpected submission response")
        return [SubmissionRecord.model_validate(row) for row in rows]
    except (ValueError, TypeError):
        raise HTTPException(status_code=502, detail="Invalid response from submission service") from None


@app.get(
    "/api/v1/moderation/submissions",
    response_model=list[ModeratorSubmission],
    tags=["moderation"],
    dependencies=[Depends(require_submission_workspace_enabled)],
)
async def list_pending_submissions(
    authorization: Annotated[str | None, Header()] = None,
    user: CurrentUser = Depends(require_moderator),
    settings: SupabaseSettings = Depends(get_settings),
    client: httpx.AsyncClient = Depends(get_http_client),
) -> list[ModeratorSubmission]:
    """List pending submissions only after a live database role check; RLS also applies."""
    token = bearer_token(authorization)
    try:
        response = await client.get(
            f"{settings.url}/rest/v1/submissions",
            params={
                "select": "id,proposed_name,proposed_onion_address,proposed_description,category_id,evidence_reference,status,created_at",
                "status": "eq.PENDING_REVIEW",
                "order": "created_at.asc",
                "limit": "100",
            },
            headers=user_headers(settings, token),
        )
    except httpx.HTTPError:
        raise HTTPException(status_code=503, detail="Moderation queue unavailable") from None
    if response.status_code != 200:
        raise HTTPException(status_code=503, detail="Moderation queue unavailable")
    try:
        rows = response.json()
        if not isinstance(rows, list):
            raise ValueError("Unexpected moderation response")
        return [ModeratorSubmission.model_validate(row) for row in rows]
    except (ValueError, TypeError):
        raise HTTPException(status_code=502, detail="Invalid response from moderation service") from None


@app.post(
    "/api/v1/moderation/submissions/{submission_id}/decision",
    response_model=ModerationDecisionRecord,
    tags=["moderation"],
    dependencies=[Depends(require_submission_workspace_enabled)],
)
async def decide_submission(
    submission_id: UUID,
    payload: ModerationDecisionCreate,
    authorization: Annotated[str | None, Header()] = None,
    user: CurrentUser = Depends(require_moderator),
    settings: SupabaseSettings = Depends(get_settings),
    client: httpx.AsyncClient = Depends(get_http_client),
) -> ModerationDecisionRecord:
    """Delegate decision and audit insertion to one database transaction."""
    token = bearer_token(authorization)
    try:
        response = await client.post(
            f"{settings.url}/rest/v1/rpc/moderate_submission",
            headers=user_headers(settings, token),
            json={
                "p_submission_id": str(submission_id),
                "p_decision": payload.decision.value,
                "p_reason": payload.reason,
            },
        )
    except httpx.HTTPError:
        raise HTTPException(status_code=503, detail="Moderation service unavailable") from None
    if response.status_code != 200:
        if response.status_code == 404:
            raise HTTPException(status_code=404, detail="Submission not found")
        if response.status_code in (400, 409, 422):
            raise HTTPException(status_code=409, detail="Submission could not be decided")
        if response.status_code == 401:
            raise HTTPException(status_code=401, detail="Authentication required")
        if response.status_code == 403:
            raise HTTPException(status_code=403, detail="Moderator access required")
        raise HTTPException(status_code=503, detail="Moderation service unavailable")
    try:
        rows = response.json()
        if not isinstance(rows, list) or len(rows) != 1:
            raise ValueError("Unexpected moderation response")
        return ModerationDecisionRecord.model_validate(rows[0])
    except (ValueError, TypeError):
        raise HTTPException(status_code=502, detail="Invalid response from moderation service") from None



@app.post(
    "/api/v1/moderation/listings/{listing_id}/verification",
    response_model=VerificationRecord,
    tags=["verification"],
    dependencies=[Depends(require_submission_workspace_enabled)],
)
async def record_verification(
    listing_id: UUID,
    payload: VerificationCreate,
    authorization: Annotated[str | None, Header()] = None,
    user: CurrentUser = Depends(require_moderator),
    settings: SupabaseSettings = Depends(get_settings),
    client: httpx.AsyncClient = Depends(get_http_client),
) -> VerificationRecord:
    """Record a moderator-reviewed authenticity decision with its evidence basis."""
    token = bearer_token(authorization)
    try:
        response = await client.post(
            f"{settings.url}/rest/v1/rpc/record_listing_verification",
            headers=user_headers(settings, token),
            json={
                "p_listing_id": str(listing_id),
                "p_outcome": payload.outcome.value,
                "p_evidence_summary": payload.evidence_summary,
                "p_evidence_reference": payload.evidence_reference,
                "p_next_review_at": payload.next_review_at.isoformat() if payload.next_review_at else None,
            },
        )
    except httpx.HTTPError:
        raise HTTPException(status_code=503, detail="Verification service unavailable") from None
    if response.status_code != 200:
        if response.status_code == 404:
            raise HTTPException(status_code=404, detail="Active listing not found")
        if response.status_code == 403:
            raise HTTPException(status_code=403, detail="Moderator access required")
        if response.status_code in (400, 422):
            raise HTTPException(status_code=422, detail="Verification record was not accepted")
        raise HTTPException(status_code=503, detail="Verification service unavailable")
    try:
        rows = response.json()
        if not isinstance(rows, list) or len(rows) != 1:
            raise ValueError("Unexpected verification response")
        return VerificationRecord.model_validate(rows[0])
    except (ValueError, TypeError):
        raise HTTPException(status_code=502, detail="Invalid response from verification service") from None


@app.get(
    "/api/v1/moderation/listings/{listing_id}/verification",
    response_model=list[VerificationRecord],
    tags=["verification"],
    dependencies=[Depends(require_submission_workspace_enabled)],
)
async def list_verification_history(
    listing_id: UUID,
    authorization: Annotated[str | None, Header()] = None,
    user: CurrentUser = Depends(require_moderator),
    settings: SupabaseSettings = Depends(get_settings),
    client: httpx.AsyncClient = Depends(get_http_client),
) -> list[VerificationRecord]:
    """Return private evidence decision metadata to moderators only."""
    token = bearer_token(authorization)
    try:
        response = await client.get(
            f"{settings.url}/rest/v1/verification_records",
            params={
                "select": "id,listing_id,outcome,reviewer_id,reviewed_at,next_review_at,evidence_summary,evidence_reference",
                "listing_id": f"eq.{listing_id}",
                "order": "reviewed_at.desc",
                "limit": "50",
            },
            headers=user_headers(settings, token),
        )
    except httpx.HTTPError:
        raise HTTPException(status_code=503, detail="Verification history unavailable") from None
    if response.status_code != 200:
        raise HTTPException(status_code=503, detail="Verification history unavailable")
    try:
        rows = response.json()
        if not isinstance(rows, list):
            raise ValueError("Unexpected verification history")
        return [VerificationRecord.model_validate(row) for row in rows]
    except (ValueError, TypeError):
        raise HTTPException(status_code=502, detail="Invalid verification history") from None


@app.post(
    "/api/v1/moderation/listings/{listing_id}/availability",
    response_model=AvailabilityCheckRecord,
    tags=["availability"],
    dependencies=[Depends(require_submission_workspace_enabled)],
)
async def record_availability(
    listing_id: UUID,
    payload: AvailabilityCheckCreate,
    authorization: Annotated[str | None, Header()] = None,
    user: CurrentUser = Depends(require_moderator),
    settings: SupabaseSettings = Depends(get_settings),
    client: httpx.AsyncClient = Depends(get_http_client),
) -> AvailabilityCheckRecord:
    """Record a timestamped manual observation without changing authenticity."""
    token = bearer_token(authorization)
    try:
        response = await client.post(
            f"{settings.url}/rest/v1/rpc/record_availability_check",
            headers=user_headers(settings, token),
            json={
                "p_listing_id": str(listing_id),
                "p_outcome": payload.outcome.value,
                "p_observation": payload.observation,
            },
        )
    except httpx.HTTPError:
        raise HTTPException(status_code=503, detail="Availability service unavailable") from None
    if response.status_code != 200:
        if response.status_code == 404:
            raise HTTPException(status_code=404, detail="Active listing not found")
        if response.status_code == 403:
            raise HTTPException(status_code=403, detail="Moderator access required")
        if response.status_code in (400, 422):
            raise HTTPException(status_code=422, detail="Availability observation was not accepted")
        raise HTTPException(status_code=503, detail="Availability service unavailable")
    try:
        rows = response.json()
        if not isinstance(rows, list) or len(rows) != 1:
            raise ValueError("Unexpected availability response")
        return AvailabilityCheckRecord.model_validate(rows[0])
    except (ValueError, TypeError):
        raise HTTPException(status_code=502, detail="Invalid availability response") from None


@app.get(
    "/api/v1/moderation/listings/{listing_id}/availability",
    response_model=list[AvailabilityCheckRecord],
    tags=["availability"],
    dependencies=[Depends(require_submission_workspace_enabled)],
)
async def list_availability_history(
    listing_id: UUID,
    authorization: Annotated[str | None, Header()] = None,
    user: CurrentUser = Depends(require_moderator),
    settings: SupabaseSettings = Depends(get_settings),
    client: httpx.AsyncClient = Depends(get_http_client),
) -> list[AvailabilityCheckRecord]:
    """Return timestamped observation history to moderators."""
    token = bearer_token(authorization)
    try:
        response = await client.get(
            f"{settings.url}/rest/v1/availability_checks",
            params={
                "select": "id,listing_id,outcome,checked_at,observation",
                "listing_id": f"eq.{listing_id}",
                "order": "checked_at.desc",
                "limit": "50",
            },
            headers=user_headers(settings, token),
        )
    except httpx.HTTPError:
        raise HTTPException(status_code=503, detail="Availability history unavailable") from None
    if response.status_code != 200:
        raise HTTPException(status_code=503, detail="Availability history unavailable")
    try:
        rows = response.json()
        if not isinstance(rows, list):
            raise ValueError("Unexpected availability history")
        return [AvailabilityCheckRecord.model_validate(row) for row in rows]
    except (ValueError, TypeError):
        raise HTTPException(status_code=502, detail="Invalid availability history") from None


@app.post(
    "/api/v1/listings/{listing_id}/reports",
    response_model=RiskReportReceipt,
    status_code=status.HTTP_201_CREATED,
    tags=["reports"],
    dependencies=[Depends(require_submission_workspace_enabled)],
)
async def submit_risk_report(
    listing_id: UUID,
    payload: RiskReportCreate,
    authorization: Annotated[str | None, Header()] = None,
    user: CurrentUser = Depends(require_user),
    settings: SupabaseSettings = Depends(get_settings),
    client: httpx.AsyncClient = Depends(get_http_client),
) -> RiskReportReceipt:
    """Submit a private allegation; reporter identity and description are never public."""
    token = bearer_token(authorization)
    try:
        response = await client.post(
            f"{settings.url}/rest/v1/rpc/submit_risk_report",
            headers=user_headers(settings, token),
            json={
                "p_listing_id": str(listing_id),
                "p_reason_code": payload.reason_code,
                "p_description": payload.description,
            },
        )
    except httpx.HTTPError:
        raise HTTPException(status_code=503, detail="Report service unavailable") from None
    if response.status_code != 200:
        if response.status_code == 404:
            raise HTTPException(status_code=404, detail="Active listing not found")
        if response.status_code == 429:
            raise HTTPException(status_code=429, detail="Report limit reached; try again later")
        if response.status_code in (400, 422):
            raise HTTPException(status_code=422, detail="Report could not be accepted")
        raise HTTPException(status_code=503, detail="Report service unavailable")
    try:
        rows = response.json()
        if not isinstance(rows, list) or len(rows) != 1:
            raise ValueError("Unexpected report response")
        return RiskReportReceipt.model_validate(rows[0])
    except (ValueError, TypeError):
        raise HTTPException(status_code=502, detail="Invalid report response") from None


@app.get(
    "/api/v1/moderation/reports",
    response_model=list[ModeratorRiskReport],
    tags=["reports"],
    dependencies=[Depends(require_submission_workspace_enabled)],
)
async def list_risk_reports(
    authorization: Annotated[str | None, Header()] = None,
    user: CurrentUser = Depends(require_moderator),
    settings: SupabaseSettings = Depends(get_settings),
    client: httpx.AsyncClient = Depends(get_http_client),
) -> list[ModeratorRiskReport]:
    """Return private reports, reporter identity, and triage notes to moderators only."""
    token = bearer_token(authorization)
    try:
        response = await client.get(
            f"{settings.url}/rest/v1/risk_reports",
            params={
                "select": "id,listing_id,reporter_id,reason_code,description,status,severity,assigned_to,internal_note,created_at,updated_at,resolved_at",
                "status": "in.(NEW,TRIAGED,ESCALATED)",
                "order": "created_at.asc",
                "limit": "100",
            },
            headers=user_headers(settings, token),
        )
    except httpx.HTTPError:
        raise HTTPException(status_code=503, detail="Risk report queue unavailable") from None
    if response.status_code != 200:
        raise HTTPException(status_code=503, detail="Risk report queue unavailable")
    try:
        rows = response.json()
        if not isinstance(rows, list):
            raise ValueError("Unexpected risk report queue")
        return [ModeratorRiskReport.model_validate(row) for row in rows]
    except (ValueError, TypeError):
        raise HTTPException(status_code=502, detail="Invalid risk report queue") from None


@app.post(
    "/api/v1/moderation/reports/{report_id}/triage",
    response_model=RiskReportTriageRecord,
    tags=["reports"],
    dependencies=[Depends(require_submission_workspace_enabled)],
)
async def triage_risk_report(
    report_id: UUID,
    payload: RiskReportTriageCreate,
    authorization: Annotated[str | None, Header()] = None,
    user: CurrentUser = Depends(require_moderator),
    settings: SupabaseSettings = Depends(get_settings),
    client: httpx.AsyncClient = Depends(get_http_client),
) -> RiskReportTriageRecord:
    """Triage, escalate, resolve, or dismiss a private report with an audit record."""
    token = bearer_token(authorization)
    try:
        response = await client.post(
            f"{settings.url}/rest/v1/rpc/triage_risk_report",
            headers=user_headers(settings, token),
            json={
                "p_report_id": str(report_id),
                "p_status": payload.status.value,
                "p_severity": payload.severity.value,
                "p_listing_risk_status": payload.listing_risk_status.value,
                "p_internal_note": payload.internal_note,
            },
        )
    except httpx.HTTPError:
        raise HTTPException(status_code=503, detail="Risk triage service unavailable") from None
    if response.status_code != 200:
        if response.status_code == 404:
            raise HTTPException(status_code=404, detail="Risk report not found")
        if response.status_code == 403:
            raise HTTPException(status_code=403, detail="Moderator access required")
        if response.status_code in (400, 409, 422):
            raise HTTPException(status_code=409, detail="Risk report could not be triaged")
        raise HTTPException(status_code=503, detail="Risk triage service unavailable")
    try:
        rows = response.json()
        if not isinstance(rows, list) or len(rows) != 1:
            raise ValueError("Unexpected risk triage response")
        return RiskReportTriageRecord.model_validate(rows[0])
    except (ValueError, TypeError):
        raise HTTPException(status_code=502, detail="Invalid risk triage response") from None
