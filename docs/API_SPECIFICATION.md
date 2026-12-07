# API Specification — v1

This specification records implemented v1 endpoints and planned endpoints. Supabase Auth validates bearer tokens; Supabase PostgREST enforces row-level security using the caller's token. The API uses only the public anon key and never a service-role key.

Base path: /api/v1

## Public endpoints

### GET /health
Returns a minimal health response.

### GET /categories and GET /listings
Planned public discovery endpoints. Listings must expose active approved records only.

## Authenticated submitter endpoints

### POST /submissions
**Implemented.** Creates a pending submission. Supabase Auth validates the bearer token; the verified user ID is assigned server-side. Input fields are allowlisted and v3 onion addresses are checksum-validated. The caller JWT is forwarded to PostgREST so database RLS remains authoritative.

### GET /submissions/mine
**Implemented.** Returns at most 100 submissions for the verified user, with a safe response projection. Explicit owner filter and database RLS both constrain results.

## Moderator endpoints

### GET /moderation/submissions
**Implemented.** Returns at most 100 pending submissions in creation order. The API checks the caller current profiles.role using their bearer token. PostgreSQL RLS independently limits cross-user submission reads to moderators and administrators. The moderator response includes the evidence reference; it is not included in submitter or public projections.

### POST /moderation/submissions/{id}/decision
**Implemented.** Accepts only APPROVED or REJECTED and requires a reason of 3–2000 characters. The API checks the live profile role, then calls public.moderate_submission with the caller JWT. The database function rechecks the role, locks the pending submission, records the decision, and inserts the audit event in one transaction. Repeated decisions are rejected.

Approval creates an active listing with authenticity UNVERIFIED, availability UNKNOWN, and risk NO_KNOWN_CONCERNS_REPORTED. Approval does not imply that the onion service is authentic, safe, or available. Duplicate onion addresses or other listing constraint failures abort the transaction, leaving no partial decision or audit row.

## Authorization and audit guarantees
- The API never trusts client-supplied role or actor identifiers.
- Role is read from the current profiles row, not user-editable auth metadata.
- Authenticated users have no direct UPDATE privilege on submissions.
- The database decision function independently rejects non-moderators.
- Moderation audit rows are appended inside the same transaction as the decision.
- The service-role key is not used.

## Public listing response
Must never contain submitter email, private moderator notes, private evidence, authentication data, or internal audit metadata.

## Validation and errors
- Validate UUID path identifiers and checksum-valid Tor v3 onion addresses.
- Limit request body size and text lengths.
- Escape output at rendering boundaries.
- Apply rate limits to authentication, search, submissions, and reports.
- Never fetch submitted evidence URLs from the API server.

Hosted database migrations require separate approval.
