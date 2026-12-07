"""Explicit API schemas. Private moderation fields have separate allowlists."""

from datetime import datetime
from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from .onion import is_valid_v3_onion_address


class PublicStatus(StrEnum):
    authenticity = "VERIFIED"
    authenticity_unverified = "UNVERIFIED"
    authenticity_disputed = "DISPUTED"


class AvailabilityStatus(StrEnum):
    unknown = "UNKNOWN"
    available = "AVAILABLE"
    unavailable = "UNAVAILABLE"
    check_failed = "CHECK_FAILED"


class RiskStatus(StrEnum):
    no_known_concerns = "NO_KNOWN_CONCERNS_REPORTED"
    caution = "CAUTION"
    high_risk = "HIGH_RISK"
    under_investigation = "UNDER_INVESTIGATION"


class PublicCategory(BaseModel):
    """Public category projection; internal activation and audit fields are excluded."""

    model_config = ConfigDict(extra="forbid")

    id: UUID
    slug: str = Field(min_length=1, max_length=100)
    name: str = Field(min_length=1, max_length=80)
    description: str = Field(max_length=500)


class PublicListing(BaseModel):
    """Allowlisted public projection; private fields are rejected, not serialized."""

    model_config = ConfigDict(extra="forbid")

    id: UUID
    name: str = Field(min_length=1, max_length=120)
    onion_address: str
    description: str = Field(min_length=1, max_length=2000)
    category: str = Field(min_length=1, max_length=80)
    authenticity_status: PublicStatus
    availability_status: AvailabilityStatus
    risk_status: RiskStatus
    reviewed_at: datetime | None = None
    last_checked_at: datetime | None = None

    @field_validator("onion_address")
    @classmethod
    def validate_onion_address(cls, value: str) -> str:
        if not is_valid_v3_onion_address(value):
            raise ValueError("A valid Tor v3 onion address is required")
        return value


class PublicListingPage(BaseModel):
    """Stable pagination envelope for public discovery."""

    model_config = ConfigDict(extra="forbid")

    items: list[PublicListing]
    total: int = Field(ge=0)
    page: int = Field(ge=1)
    page_size: int = Field(ge=1, le=50)
    total_pages: int = Field(ge=0)


class SubmissionCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=120)
    onion_address: str
    description: str = Field(min_length=1, max_length=2000)
    category_id: UUID
    evidence_reference: str | None = Field(default=None, max_length=500)

    @field_validator("onion_address")
    @classmethod
    def validate_onion_address(cls, value: str) -> str:
        if not is_valid_v3_onion_address(value):
            raise ValueError("A valid Tor v3 onion address is required")
        return value


class SubmissionRecord(BaseModel):
    """Safe, owner-visible projection of a user's own submission."""

    model_config = ConfigDict(extra="forbid")

    id: UUID
    proposed_name: str
    proposed_onion_address: str
    proposed_description: str
    category_id: UUID
    status: str
    created_at: datetime


class ModeratorSubmission(BaseModel):
    """Moderator-only queue projection; never used by public or submitter routes."""

    model_config = ConfigDict(extra="forbid")

    id: UUID
    proposed_name: str
    proposed_onion_address: str
    proposed_description: str
    category_id: UUID
    evidence_reference: str | None = None
    status: str
    created_at: datetime


class ModerationDecision(StrEnum):
    approved = "APPROVED"
    rejected = "REJECTED"


class ModerationDecisionCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    decision: ModerationDecision
    reason: str = Field(min_length=3, max_length=2000)

    @field_validator("reason")
    @classmethod
    def validate_reason(cls, value: str) -> str:
        if len(value.strip()) < 3:
            raise ValueError("A meaningful moderation reason is required")
        return value.strip()


class ModerationDecisionRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: UUID
    proposed_name: str
    proposed_onion_address: str
    status: ModerationDecision
    moderator_reason: str
    decided_at: datetime
