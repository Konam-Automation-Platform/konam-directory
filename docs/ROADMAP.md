# Roadmap and Implementation Backlog

## Batch overview

| Batch | Scope | Status | Exit criteria |
|---|---|---|---|
| B0 | Repository foundation and documentation | Complete | Docs, license, templates, CI baseline, backlog |
| B1 | Frontend foundation | Complete | Responsive shell, navigation, empty/loading/error states, accessibility baseline, CI and production build passed (CI #37) |
| B2 | Database and backend API | In progress | Migrations, models, auth, role enforcement, API tests |
| B3 | Directory discovery and search | In progress | Public approved listings, filters, details, pagination |
| B4 | Submissions and moderation | In progress | Submission flow, moderation queue, audit trail |
| B5 | Verification and reporting | Planned | Evidence records, risk reports, distinct status dimensions |
| B6 | Konam Browse integration | Planned | Agreed contract and tested Android handoff |
| B7 | Security and release readiness | Planned | Security tests, privacy review, release report |

## B0 — Repository foundation

- [x] Create repository, Apache-2.0 license, docs, CI, and templates.

## B1 — Frontend foundation

- [x] Responsive Next.js application shell, homepage, category shell, accessible baseline, CI quality checks.

## B2 — Database and backend

- [x] Strict public-listing and submission schemas.
- [x] Tor v3 onion syntax/version/checksum validation and tests.
- [x] Review-only PostgreSQL schema, least-privilege grants, and RLS policies.
- [x] Authenticated submission and owner listing API.
- [x] Live moderator-role checks and atomic audited moderation decisions.
- [x] PostgreSQL migration and API security tests in CI.
- [ ] Validate Supabase Auth and RLS against a disposable Supabase test project.
- [ ] Review generated OpenAPI contract.

## B3 — Discovery

- [x] Public active-category endpoint backed by the public category view.
- [x] Public approved-listing endpoint backed by the public listing view.
- [x] Category and text search filters with normalized filter input.
- [x] Bounded pagination and allowlisted sorting.
- [x] Public listing detail endpoint by UUID, with unpublished IDs hidden.
- [x] Render live categories and listings in the homepage and category pages.
- [x] Add server-rendered search, sorting, pagination, and listing detail pages.
- [x] Keep private evidence, moderator notes, and submitter data out of public UI/API projections.
- [ ] Add clear, expanded explanations of authenticity, availability, and risk statuses.
- [ ] Add featured resources and educational pages.
- [ ] Configure the frontend hosting environment with the deployed API base URL and verify end-to-end against the intended database.

## B4 — Submissions and moderation

- [ ] Build authenticated submission form.
- [ ] Add duplicate detection and rate limiting.
- [ ] Build moderator queue and detail view.
- [x] Implement approve and reject API actions with database audit trail.
- [x] Test direct API authorization and data isolation.

## B5 — Verification and reporting

- [ ] Build evidence record workflow.
- [ ] Implement authenticity outcomes and review history.
- [ ] Implement separate availability metadata.
- [ ] Implement risk reports and triage.
- [ ] Add report escalation and resolution.
- [ ] Publish clear status explanations.

## B6 — Konam Browse integration

- [ ] Inspect actual Konam Browse Android package and intent setup.
- [ ] Agree final integration contract.
- [ ] Implement explicit open action in directory.
- [ ] Implement independent browser-side validation.
- [ ] Test warnings, missing-browser fallback, and malformed input.
- [ ] Confirm Tor protections are unchanged.

## B7 — Security and release readiness

- [ ] Complete threat model and privacy review.
- [ ] Test SSRF resistance and absence of arbitrary fetches.
- [ ] Test XSS, input validation, permissions, and rate limits.
- [ ] Review dependency and workflow permissions.
- [ ] Test backup and recovery procedures.
- [ ] Complete Android and responsive usability checks.
- [ ] Produce release-readiness report.
- [ ] Obtain explicit production deployment approval.

## Delivery rules

Work in small pull requests. CI must pass before merge. Stop on security regressions, failed CI, unexpected scope changes, paid-service requirements, or production data changes. Production deployment, paid infrastructure, and destructive database operations require separate explicit approval.
