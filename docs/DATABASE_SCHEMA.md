# Database Schema — Initial Design

This document defines a logical schema only. It does not authorize or perform a database migration.

## Design rules

- Use UUID primary keys unless a table has a clear reason otherwise.
- Store timestamps in UTC using timezone-aware database types.
- Apply least-privilege grants and row-level security.
- Public views expose approved fields only.
- Keep submitter identity and moderator notes private.
- Record privileged changes in append-only audit events where feasible.
- Separate authenticity, availability, and risk dimensions.

## Tables

### profiles
- id: UUID, primary key, references the identity provider user.
- display_name: nullable text.
- role: enum of visitor, submitter, moderator, administrator (default submitter for registered accounts).
- created_at, updated_at: timestamptz.

Role changes must be restricted to trusted administrative operations.

### categories
- id: UUID, primary key.
- slug: unique text.
- name: text.
- description: text.
- is_active: boolean.
- sort_order: integer.
- created_at, updated_at: timestamptz.

### listings
- id: UUID, primary key.
- category_id: UUID, foreign key to categories.
- name: text.
- onion_address: text, unique; validated v3 onion address.
- description: text.
- claimed_operator: nullable text.
- official_reference_url: nullable text.
- authenticity_status: VERIFIED, UNVERIFIED, DISPUTED.
- availability_status: UNKNOWN, AVAILABLE, UNAVAILABLE, CHECK_FAILED.
- risk_status: NO_KNOWN_CONCERNS_REPORTED, CAUTION, HIGH_RISK, UNDER_INVESTIGATION.
- publication_status: PENDING_REVIEW, ACTIVE, SUSPENDED, ARCHIVED, REJECTED.
- submitted_by: nullable UUID.
- reviewed_by: nullable UUID.
- submitted_at, reviewed_at, last_checked_at: nullable timestamptz as appropriate.
- created_at, updated_at: timestamptz.

Only ACTIVE listings with an approved public projection are visible through public endpoints.

### submissions
- id: UUID, primary key.
- submitter_id: UUID.
- proposed_name, proposed_onion_address, proposed_description: text.
- category_id: UUID.
- evidence_reference: nullable text.
- status: PENDING_REVIEW, APPROVED, REJECTED, WITHDRAWN.
- moderator_id, moderator_reason: nullable fields.
- created_at, updated_at, decided_at: timestamptz.

### verification_records
- id: UUID, primary key.
- listing_id: UUID.
- reviewer_id: UUID.
- outcome: VERIFIED, UNVERIFIED, DISPUTED.
- evidence_summary: text.
- evidence_reference: nullable text.
- reviewed_at: timestamptz.
- next_review_at: nullable timestamptz.

Do not store sensitive whistleblower identities or private source material in this table.

### reports
- id: UUID, primary key.
- listing_id: UUID.
- reporter_id: nullable UUID.
- reason_code: enum/text.
- description: bounded text.
- status: OPEN, TRIAGED, ACTIONED, DISMISSED.
- created_at, updated_at: timestamptz.

Anonymous reporting, if enabled, requires abuse controls and must not collect unnecessary identifiers.

### reviews
- id: UUID, primary key.
- listing_id: UUID.
- author_id: UUID.
- rating: optional constrained value.
- body: bounded text.
- moderation_status: PENDING, PUBLISHED, HIDDEN.
- created_at, updated_at: timestamptz.

Reviews are not proof of authenticity or safety. Consider deferring public ratings until abuse and moderation controls are mature.

### bookmarks
- user_id: UUID.
- listing_id: UUID.
- created_at: timestamptz.
- Composite primary key: user_id, listing_id.

### moderation_actions
- id: UUID, primary key.
- actor_id: UUID.
- target_type: text.
- target_id: UUID.
- action: text.
- reason: text.
- metadata: JSONB with strict size and content limits.
- created_at: timestamptz.

### availability_checks
- id: UUID, primary key.
- listing_id: UUID.
- status: UNKNOWN, AVAILABLE, UNAVAILABLE, CHECK_FAILED.
- checked_at: timestamptz.
- method: text.
- notes: nullable text.

Initial MVP may use manually recorded checks only. Automated network checks require a separate threat model and approval.

### system_settings
- key: text, primary key.
- value: JSONB.
- updated_by: UUID.
- updated_at: timestamptz.

## Indexes and constraints

- Unique index on normalized onion address.
- Index listings by publication_status, category_id, and updated_at.
- Index submissions and reports by status and created_at.
- Full-text search index on approved listing name and description.
- Enforce valid status values with database enums or check constraints.
- Add foreign keys and deletion behavior explicitly; prefer archival over destructive deletion for moderated records.

## Row-level security intent

- Anonymous users can read only approved public listing projections and active categories.
- Submitters can read and manage only their own permitted submissions.
- Moderators can access moderation queues and private notes only through authorized server-side roles.
- Administrators can manage categories and roles under audited controls.
- No public role can write directly to listings or moderation_actions.

Exact policies must be tested before any production migration.
