import httpx
from typing import Annotated
from fastapi import Depends, FastAPI, Header, HTTPException, status

from .schemas import SubmissionCreate, SubmissionRecord
from .supabase import (
    CurrentUser,
    SupabaseSettings,
    bearer_token,
    get_http_client,
    get_settings,
    require_user,
    user_headers,
)

app = FastAPI(
    title="Konam Directory API",
    version="0.2.0",
    description=(
        "Curated directory metadata API. This service does not fetch onion URLs, "
        "proxy visitor traffic, or crawl Tor services."
    ),
)


@app.get("/api/v1/health", tags=["health"])
def health() -> dict[str, str]:
    """Return a minimal health response without infrastructure details."""
    return {"status": "ok"}


@app.post(
    "/api/v1/submissions",
    response_model=SubmissionRecord,
    status_code=status.HTTP_201_CREATED,
    tags=["submissions"],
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
    body = {
        "submitter_id": str(user.id),
        "proposed_name": payload.name,
        "proposed_onion_address": payload.onion_address,
        "proposed_description": payload.description,
        "category_id": str(payload.category_id),
        "evidence_reference": payload.evidence_reference,
        "status": "PENDING_REVIEW",
    }
    try:
        response = await client.post(
            f"{settings.url}/rest/v1/submissions",
            params={"select": "id,proposed_name,proposed_onion_address,proposed_description,category_id,status,created_at"},
            headers={**user_headers(settings, token), "Prefer": "return=representation"},
            json=body,
        )
    except httpx.HTTPError:
        raise HTTPException(status_code=503, detail="Submission service unavailable") from None
    if response.status_code not in (200, 201):
        if response.status_code in (400, 404, 409, 422):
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
