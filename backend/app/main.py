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
