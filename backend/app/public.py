"""Public directory discovery endpoints backed by the allowlisted PostgREST views."""

import re
from math import ceil
from typing import Annotated
from uuid import UUID

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query

from .schemas import PublicCategory, PublicListing, PublicListingPage
from .supabase import SupabaseSettings, get_http_client, get_settings

router = APIRouter(prefix="/api/v1", tags=["public directory"])

CATEGORY_SELECT = "id,slug,name,description"
LISTING_SELECT = (
    "id,name,onion_address,description,category,authenticity_status,"
    "availability_status,risk_status,reviewed_at,last_checked_at"
)
SORT_OPTIONS = {
    "recent": "updated_at.desc",
    "oldest": "updated_at.asc",
    "name_asc": "name.asc",
    "name_desc": "name.desc",
}


def _search_filter(value: str | None) -> str | None:
    """Keep PostgREST filter grammar out of user-controlled search text."""
    if value is None:
        return None
    safe = re.sub(r"[^\w\s-]", " ", value, flags=re.UNICODE)
    safe = re.sub(r"[_\s]+", " ", safe).strip()
    return safe[:80] or None


def _total_from_content_range(value: str | None, fallback: int) -> int:
    if not value:
        return fallback
    total = value.rsplit("/", 1)[-1]
    try:
        return max(0, int(total))
    except ValueError:
        return fallback


@router.get("/categories", response_model=list[PublicCategory])
async def list_public_categories(
    settings: SupabaseSettings = Depends(get_settings),
    client: httpx.AsyncClient = Depends(get_http_client),
) -> list[PublicCategory]:
    """Return active categories only; database RLS and the public view are authoritative."""
    try:
        response = await client.get(
            f"{settings.url}/rest/v1/public_categories",
            params={"select": CATEGORY_SELECT, "order": "sort_order.asc,name.asc", "limit": "100"},
            headers={"apikey": settings.anon_key},
        )
    except httpx.HTTPError:
        raise HTTPException(status_code=503, detail="Directory service unavailable") from None
    if response.status_code != 200:
        raise HTTPException(status_code=503, detail="Directory service unavailable")
    try:
        rows = response.json()
        if not isinstance(rows, list):
            raise ValueError("Unexpected category response")
        return [PublicCategory.model_validate(row) for row in rows]
    except (ValueError, TypeError):
        raise HTTPException(status_code=502, detail="Invalid response from directory service") from None


@router.get("/listings", response_model=PublicListingPage)
async def list_public_listings(
    page: Annotated[int, Query(ge=1, le=100000)] = 1,
    page_size: Annotated[int, Query(ge=1, le=50)] = 20,
    category: Annotated[str | None, Query(min_length=1, max_length=100, pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$")] = None,
    q: Annotated[str | None, Query(max_length=120)] = None,
    sort: Annotated[str, Query(pattern=r"^(recent|oldest|name_asc|name_desc)$")] = "recent",
    settings: SupabaseSettings = Depends(get_settings),
    client: httpx.AsyncClient = Depends(get_http_client),
) -> PublicListingPage:
    """Return only active public-view records with bounded filters, sorting, and pagination."""
    params: dict[str, str] = {
        "select": LISTING_SELECT,
        "order": SORT_OPTIONS[sort],
        "limit": str(page_size),
        "offset": str((page - 1) * page_size),
    }
    if category:
        params["category"] = f"eq.{category}"
    search = _search_filter(q)
    if search:
        params["or"] = f"(name.ilike.*{search}*,description.ilike.*{search}*)"

    try:
        response = await client.get(
            f"{settings.url}/rest/v1/public_listings",
            params=params,
            headers={"apikey": settings.anon_key, "Prefer": "count=exact"},
        )
    except httpx.HTTPError:
        raise HTTPException(status_code=503, detail="Directory service unavailable") from None
    if response.status_code != 200:
        raise HTTPException(status_code=503, detail="Directory service unavailable")
    try:
        rows = response.json()
        if not isinstance(rows, list):
            raise ValueError("Unexpected listing response")
        items = [PublicListing.model_validate(row) for row in rows]
        total = _total_from_content_range(response.headers.get("content-range"), len(items))
        return PublicListingPage(
            items=items,
            total=total,
            page=page,
            page_size=page_size,
            total_pages=ceil(total / page_size) if total else 0,
        )
    except (ValueError, TypeError):
        raise HTTPException(status_code=502, detail="Invalid response from directory service") from None


@router.get("/listings/{listing_id}", response_model=PublicListing)
async def get_public_listing(
    listing_id: UUID,
    settings: SupabaseSettings = Depends(get_settings),
    client: httpx.AsyncClient = Depends(get_http_client),
) -> PublicListing:
    """Return one approved public listing by stable UUID; unpublished rows remain invisible."""
    try:
        response = await client.get(
            f"{settings.url}/rest/v1/public_listings",
            params={
                "select": LISTING_SELECT,
                "id": f"eq.{listing_id}",
                "limit": "1",
            },
            headers={"apikey": settings.anon_key},
        )
    except httpx.HTTPError:
        raise HTTPException(status_code=503, detail="Directory service unavailable") from None
    if response.status_code != 200:
        raise HTTPException(status_code=503, detail="Directory service unavailable")
    try:
        rows = response.json()
        if not isinstance(rows, list):
            raise ValueError("Unexpected listing response")
        if not rows:
            raise HTTPException(status_code=404, detail="Listing not found")
        return PublicListing.model_validate(rows[0])
    except HTTPException:
        raise
    except (ValueError, TypeError):
        raise HTTPException(status_code=502, detail="Invalid response from directory service") from None
