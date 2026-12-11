# Database Schema — Initial Design

This document defines the logical schema and migration intent. It does not authorize or perform a hosted database migration.

## Design rules

- Use UUID primary keys unless a table has a clear reason otherwise.
- Store timestamps in UTC using timezone-aware database types.
- Apply least-privilege grants and row-level security.
- Public views expose approved fields only.
- Keep submitter identity, reporter identity, evidence references, and moderator notes private.
- Record privileged changes in append-only audit events.
- Keep authenticity, availability, and risk as independent dimensions.

## Core tables

### profiles
- id: UUID, primary key, references the identity provider user.
- display_name: nullable text.
- role: submitter, moderator, administrator (default submitter for registered accounts).
- created_at, updated_at: timestamptz.

Role changes require a trusted administrative process.

### categories
- id, slug, name, description, is_active, sort_order, created_at, updated_at.

### listings
- id, category_id, name, onion_address, description, claimed_operator, official_reference_url.
- authenticity_status: VERIFIED, UNVERIFIED, DISPUTED.
- availability_status: UNKNOWN, AVAILABLE, UNAVAILABLE, CHECK_FAILED.
- risk_status: NO_KNOWN_CONCERNS_REPORTED, CAUTION, HIGH_RISK, UNDER_INVESTIGATION.
- publication_status: PENDING_REVIEW, ACTIVE, SUSPENDED, ARCHIVED, REJECTED.
- submitted_by, reviewed_by, submitted_at, reviewed_at, last_checked_at, created_at, updated_at.

Only ACTIVE listings with an approved public projection are visible through public endpoints.

### submissions
- id, submitter_id, proposed_name, proposed_onion_address, proposed_description, category_id, evidence_reference.
- status: PENDING_REVIEW, APPROVED, REJECTED, WITHDRAWN.
- moderator_id, moderator_reason, created_at, updated_at, decided_at.

### verification_records
- id, listing_id, reviewer_id, outcome, evidence_summary, evidence_reference, reviewed_at, next_review_at.
- Every decision records the responsible reviewer and evidence basis.
- Evidence references and summaries are moderator-only; do not put private source identities or sensitive material here.

### availability_checks
- id, listing_id, checked_by, outcome, observation, checked_at, created_at.
- Each observation is timestamped and retained as history.
- Availability updates do not change authenticity status.

### risk_reports
- id, listing_id, reporter_id, reason_code, description.
- status: NEW, TRIAGED, ESCALATED, RESOLVED, DISMISSED.
- severity: LOW, MEDIUM, HIGH, CRITICAL.
- assigned_to, internal_note, created_at, updated_at, resolved_at.
- Reporter identity, allegation details, and internal notes are private to moderators/administrators.

### moderation_actions
- id, actor_id, target_type, target_id, action, reason, metadata, created_at.
- Append-only audit trail for privileged actions.

## Public status interpretation

- VERIFIED means the recorded evidence supports the claimed identity/ownership; it is not a safety guarantee.
- UNVERIFIED means identity/ownership has not been established to the required evidence threshold.
- DISPUTED means credible conflicting evidence or an impersonation concern exists.
- AVAILABLE/UNAVAILABLE/CHECK_FAILED describe only an observation at its recorded time.
- NO_KNOWN_CONCERNS_REPORTED means no report is currently reflected in the public risk summary; it does not mean safe or risk-free.
- CAUTION, HIGH_RISK, and UNDER_INVESTIGATION are moderator-set risk summaries. Individual reports and allegations are not published as confirmed facts.

## Row-level security intent

- Anonymous users can read only approved public listing projections and active categories.
- Submitters can read only their own permitted submissions and cannot read risk reports.
- Moderators can read private verification, availability, and risk records.
- No public role can write directly to listings or moderation audit records.
- Privileged writes use authenticated database functions that verify the live profile role.

## Migration and deployment

The numbered SQL files are review artifacts and are tested in ephemeral PostgreSQL CI. Hosted application requires a separate explicit approval. Automated onion crawling and automated trust decisions are out of scope.
