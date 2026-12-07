"""Supabase Auth and PostgREST adapter.

Only the operator-configured Supabase project URL is contacted. The caller's
access token is forwarded; the service-role key is never used or accepted.
"""
from collections.abc import AsyncIterator
from dataclasses import dataclass
import os
from typing import Annotated, Any
from urllib.parse import urlparse
from uuid import UUID

import httpx
from fastapi import Depends, Header, HTTPException, status


@dataclass(frozen=True)
class SupabaseSettings:
    url: str
    anon_key: str


def get_settings() -> SupabaseSettings:
    url = os.getenv("SUPABASE_URL", "").rstrip("/")
    anon_key = os.getenv("SUPABASE_ANON_KEY", "")
    parsed = urlparse(url)
    if (
        parsed.scheme != "https"
        or not parsed.netloc
        or parsed.username
        or parsed.password
        or parsed.query
        or parsed.fragment
        or not anon_key
    ):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication service is not configured",
        )
    return SupabaseSettings(url=url, anon_key=anon_key)


async def get_http_client() -> AsyncIterator[httpx.AsyncClient]:
    async with httpx.AsyncClient(timeout=8.0, follow_redirects=False) as client:
        yield client


@dataclass(frozen=True)
class CurrentUser:
    id: UUID


async def require_user(
    authorization: Annotated[str | None, Header()] = None,
    settings: SupabaseSettings = Depends(get_settings),
    client: httpx.AsyncClient = Depends(get_http_client),
) -> CurrentUser:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Authentication required")
    token = authorization[7:].strip()
    if not token or len(token) > 8192:
        raise HTTPException(status_code=401, detail="Invalid access token")

    try:
        response = await client.get(
            f"{settings.url}/auth/v1/user",
            headers={"apikey": settings.anon_key, "Authorization": f"Bearer {token}"},
        )
    except httpx.HTTPError:
        raise HTTPException(status_code=503, detail="Authentication service unavailable") from None

    if response.status_code in (401, 403):
        raise HTTPException(status_code=401, detail="Invalid or expired access token")
    if response.status_code != 200:
        raise HTTPException(status_code=503, detail="Authentication service unavailable")
    try:
        user_id = UUID(response.json()["id"])
    except (KeyError, TypeError, ValueError):
        raise HTTPException(status_code=401, detail="Invalid authentication response") from None
    return CurrentUser(id=user_id)


def user_headers(settings: SupabaseSettings, token: str) -> dict[str, str]:
    return {
        "apikey": settings.anon_key,
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    }


def bearer_token(authorization: str | None) -> str:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Authentication required")
    return authorization[7:].strip()
