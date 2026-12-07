"""Explicit API schemas. Public responses intentionally exclude private fields."""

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
