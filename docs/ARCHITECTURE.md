# Architecture — Konam Directory

## 1. System context

Konam Directory is a public discovery and information service. It stores curated listing metadata and moderation evidence. It does not transport visitor traffic to onion services and does not proxy or render remote onion content.

## 2. Logical components

1. **Web client:** Responsive Next.js application for public discovery, account workflows, and administration.
2. **API:** FastAPI service exposing public read endpoints and authenticated submission/moderation endpoints.
3. **Database:** PostgreSQL, proposed through Supabase, with row-level security and migrations.
4. **Identity:** Supabase Auth or a compatible identity provider; roles are enforced by trusted server-side policy.
5. **CI:** GitHub Actions for linting, type checks, tests, dependency checks, and build validation.
6. **Browser handoff:** Explicit deep-link contract to Konam Browse. The directory never handles browser traffic.

## 3. Trust boundaries

- Browser to web client: all input is untrusted.
- Web client to API: authentication tokens are untrusted until verified.
- API to database: service credentials remain server-side; least privilege is required.
- Public listing content: treated as untrusted, sanitized output.
- Moderator interface: privileged operations require server-side authorization and audit records.
- External references: stored as evidence strings; never fetched automatically by the application.

## 4. Data flow

Public visitor -> web client -> read-only public API -> approved listing records.

Submitter -> authenticated web client -> API validation -> pending submission record.

Moderator -> authenticated privileged interface -> policy checks -> moderation action and audit record.

Visitor -> explicit open action -> OS link resolver -> Konam Browse. No server-side relay is involved.

## 5. Proposed technology

- Frontend: Next.js, React, TypeScript, Tailwind CSS.
- API: Python FastAPI with Pydantic validation.
- Database: PostgreSQL via Supabase.
- Identity: Supabase Auth, subject to role and row-level security design.
- CI: GitHub Actions.
- Hosting candidate: Render.

These are proposed choices. No cloud resource is created by this architecture document. Free-tier limits and data-residency requirements must be reviewed before hosting decisions.

## 6. Deployment topology

The frontend and API may be deployed independently. Secrets must be configured through the hosting provider's secret manager, never committed. Production deployment requires separate explicit approval and a release-readiness review.

## 7. Availability and resilience

- Public browsing should degrade gracefully if optional services are unavailable.
- The directory should not require Konam Browse to be installed.
- Search and listing read paths should remain independent of moderation workflows.
- Availability-check metadata must be timestamped and may become stale.
- Backups, retention, recovery objectives, and monitoring must be defined before production.

## 8. Architecture constraints

- No arbitrary server-side URL fetches.
- No unrestricted Tor crawling.
- No user traffic proxying.
- No browser-history telemetry.
- No automated trust certification.
- No production deployment or paid resource creation without approval.
