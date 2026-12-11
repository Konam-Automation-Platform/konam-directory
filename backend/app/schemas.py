"""Explicit API schemas. Private moderation fields have separate allowlists."""

from datetime import datetime
from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, computed_field, field_validator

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

    @computed_field
    @property
    def authenticity_explanation(self) -> str:
        return {
            PublicStatus.authenticity: "Available evidence supports the listed identity. This is not a safety guarantee.",
            PublicStatus.authenticity_unverified: "The listed identity has not been independently established.",
            PublicStatus.authenticity_disputed: "Conflicting evidence or an identity concern is under review.",
        }[self.authenticity_status]

    @computed_field
    @property
    def availability_explanation(self) -> str:
        return {
            AvailabilityStatus.unknown: "Availability has not been checked; this says nothing about safety or authenticity.",
            AvailabilityStatus.available: "A check observed a response at the time shown; this does not establish safety or authenticity.",
            AvailabilityStatus.unavailable: "A check did not observe a response at the time shown; this may be temporary.",
            AvailabilityStatus.check_failed: "The check could not complete; no conclusion about the service can be drawn.",
        }[self.availability_status]

    @computed_field
    @property
    def risk_explanation(self) -> str:
        return {
            RiskStatus.no_known_concerns: "No concerns are currently reflected in the directory's reviewed risk status. This does not mean risk-free.",
            RiskStatus.caution: "A moderator has marked this listing for caution; review the available context carefully.",
            RiskStatus.high_risk: "A moderator has marked this listing as high risk.",
            RiskStatus.under_investigation: "A risk concern is under moderator investigation; allegations are not confirmed facts.",
        }[self.risk_status]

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


class VerificationCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    outcome: PublicStatus
    evidence_summary: str = Field(min_length=10, max_length=4000)
    evidence_reference: str | None = Field(default=None, max_length=1000)
    next_review_at: datetime | None = None

    @field_validator("evidence_summary")
    @classmethod
    def validate_evidence_summary(cls, value: str) -> str:
        if len(value.strip()) < 10:
            raise ValueError("A meaningful evidence summary is required")
        return value.strip()


class VerificationRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: UUID
    listing_id: UUID
    outcome: PublicStatus
    reviewer_id: UUID
    reviewed_at: datetime
    next_review_at: datetime | None = None
    evidence_summary: str
    evidence_reference: str | None = None


class AvailabilityCheckCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    outcome: AvailabilityStatus
    observation: str | None = Field(default=None, max_length=1000)


class AvailabilityCheckRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: UUID
    listing_id: UUID
    outcome: AvailabilityStatus
    checked_at: datetime
    observation: str | None = None


class RiskReportCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reason_code: str = Field(pattern=r"^[a-z][a-z0-9_-]{1,39}$")
    description: str = Field(min_length=20, max_length=4000)

    @field_validator("description")
    @classmethod
    def validate_report_description(cls, value: str) -> str:
        if len(value.strip()) < 20:
            raise ValueError("Please provide at least 20 characters of report detail")
        return value.strip()


class RiskReportStatus(StrEnum):
    new = "NEW"
    triaged = "TRIAGED"
    escalated = "ESCALATED"
    resolved = "RESOLVED"
    dismissed = "DISMISSED"


class RiskReportSeverity(StrEnum):
    low = "LOW"
    medium = "MEDIUM"
    high = "HIGH"
    critical = "CRITICAL"


class RiskReportTriageCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: RiskReportStatus
    severity: RiskReportSeverity
    listing_risk_status: RiskStatus
    internal_note: str | None = Field(default=None, max_length=4000)


class RiskReportReceipt(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: UUID
    status: RiskReportStatus
    created_at: datetime


class ModeratorRiskReport(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: UUID
    listing_id: UUID
    reporter_id: UUID
    reason_code: str
    description: str
    status: RiskReportStatus
    severity: RiskReportSeverity
    assigned_to: UUID | None = None
    internal_note: str | None = None
    created_at: datetime
    updated_at: datetime
    resolved_at: datetime | None = None


class RiskReportTriageRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: UUID
    status: RiskReportStatus
    severity: RiskReportSeverity
    updated_at: datetime
