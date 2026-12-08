# API Specification — v1

This specification records implemented v1 endpoints. Supabase Auth validates bearer tokens for authenticated routes; Supabase PostgREST enforces row-level security using the caller's token. Public discovery uses only the public anon key and allowlisted database views. The API never uses a service-role key.

Base path: /api/v1

## Public endpoints

### GET /health
Returns a minimal health response.

### GET /categories
**Implemented.** Returns active categories from `public.public_categories`, ordered by configured sort order and name. The response excludes internal activation and audit fields.

### GET /listings
**Implemented.** Returns active listings from `public.public_listings` only. Supports:
- `page` (1–100000, default 1)
- `page_size` (1–50, default 20)
- `category` (category slug)
- `q` (bounded text search across listing name and description)
- `sort` (`recent`, `oldest`, `name_asc`, or `name_desc`)

The response contains `items`, `total`, `page`, `page_size`, and `total_pages`. Search text is normalized before being passed into PostgREST filter syntax. Sort fields are allowlisted. Database RLS and the public view remain authoritative for active-publication filtering. No submitted, pending, rejected, suspended, or archived record is returned.

### GET /listings/{listing_id}
**Implemented.** Returns one listing by UUID from `public.public_listings`. Unknown and unpublished IDs return 404. The response uses exactly the same strict allowlisted public projection as search results.

Public listing responses never expose submitter identity, private evidence references, moderator notes, auth data, or moderation audit metadata. The API does not fetch onion destinations or evidence URLs.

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

## Validation and errors
- Validate UUID path identifiers and checksum-valid Tor v3 onion addresses.
- Limit request body size and text lengths.
- Escape output at rendering boundaries.
- Apply rate limits to authentication, search, submissions, and reports.
- Never fetch submitted evidence URLs from the API server.

Hosted database migrations require separate approval.
