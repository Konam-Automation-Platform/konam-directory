# API Specification — v1 Proposal

This is a proposed contract. Endpoints are not implemented yet.

Base path: /api/v1

## Public endpoints

### GET /health
Returns service health without exposing secrets or internal infrastructure details.

### GET /categories
Returns active public categories.

### GET /listings
Returns approved active listings only.

Query parameters:
- q: optional bounded search string.
- category: optional category slug.
- page: 1-based page number.
- page_size: bounded integer with a conservative maximum.
- sort: allowlisted values only, such as recently_reviewed or name.

### GET /listings/{id}
Returns the public projection of one active listing. Suspended, pending, rejected, and archived records must not be disclosed.

### GET /search
Optional dedicated search route; may be implemented as query parameters on GET /listings instead to avoid duplicate behavior.

### GET /featured
Returns a curated subset of approved active listings.

## Authenticated endpoints

### POST /submissions
Creates a pending submission. Requires authentication, validation, rate limiting, and abuse controls.

### GET /submissions/mine
Returns the authenticated user's own submissions.

### POST /reports
Creates a report with a bounded reason code and description. Rate limiting and duplicate-report controls are required.

## Moderator endpoints

Moderator routes must be added only with explicit server-side role enforcement:
- GET /moderation/submissions
- POST /moderation/submissions/{id}/decision
- POST /moderation/listings/{id}/status
- GET /moderation/reports
- POST /moderation/reports/{id}/decision

Every privileged action records actor, target, action, reason, and timestamp.

## Public listing response

The public representation may contain:
- id
- name
- onion_address
- description
- category
- claimed_operator, if approved for public display
- authenticity_status
- availability_status
- risk_status
- reviewed_at
- last_checked_at

It must never contain submitter email, private moderator notes, private evidence, authentication data, or internal audit metadata.

## Validation and errors

- Validate UUID path identifiers.
- Validate v3 onion address syntax and reject credentials, ports, query strings, fragments, and non-onion schemes in the onion-address field.
- Limit request body size and text lengths.
- Escape output at rendering boundaries.
- Use consistent error responses without stack traces.
- Apply rate limits to authentication, search, submissions, and reports.
- Never fetch submitted evidence URLs from the API server.

## Versioning and compatibility

Use additive changes where possible. Breaking changes require a new API version and migration notes. Publish OpenAPI documentation when the API is implemented.
