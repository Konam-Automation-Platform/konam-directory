# Roadmap and Implementation Backlog

## Batch overview

| Batch | Scope | Status | Exit criteria |
|---|---|---|---|
| B0 | Repository foundation and documentation | Complete | Docs, license, templates, CI baseline, backlog |
| B1 | Frontend foundation | Complete | Responsive shell, navigation, empty/loading/error states, accessibility baseline, CI and production build passed (CI #37) |
| B2 | Database and backend API | Planned | Migrations, models, auth, role enforcement, API tests |
| B3 | Directory discovery and search | Planned | Public approved listings, filters, details, pagination |
| B4 | Submissions and moderation | Planned | Submission flow, moderation queue, audit trail |
| B5 | Verification and reporting | Planned | Evidence records, risk reports, distinct status dimensions |
| B6 | Konam Browse integration | Planned | Agreed contract and tested Android handoff |
| B7 | Security and release readiness | Planned | Security tests, privacy review, release report |

## B0 — Repository foundation (complete; CI run #7 passed)

- [x] Create repository.
- [x] Add product requirements.
- [x] Add architecture and security documentation.
- [x] Add database and API design.
- [x] Add moderation and verification policies.
- [x] Add browser integration contract.
- [x] Add CI workflow and repository templates.
- [x] Create GitHub issue backlog (B1–B7 issues #1–#7).
- [x] Verify Apache-2.0 license detection and public repository metadata.

## B1 — Frontend foundation

- [x] Initialize Next.js and TypeScript application.
- [x] Establish accessible design tokens and component conventions.
- [x] Build responsive application shell and navigation.
- [x] Build homepage and category landing page.
- [x] Add empty, not-found, loading, and network-error/offline guidance states.
- [x] Add baseline accessibility checks and component tests.
- [x] Verify lint, type checks, tests, and production build (CI #37).

## B2 — Database and backend

- [ ] Initialize FastAPI service and configuration.
- [x] Define initial strict Pydantic public-listing and submission schemas.
- [x] Implement strict v3 onion address syntax, version, and checksum validation with unit tests.
- [x] Prepare initial PostgreSQL schema migration and least-privilege/RLS policies for review (not applied).
- [ ] Validate Supabase Auth integration, role enforcement, and RLS policies against a disposable PostgreSQL/Supabase test environment.
- [x] Define allowlisted public listing/category projections and private moderation access policies in the review-only migration.
- [x] Add initial health-endpoint and schema/validation API tests to CI.\n- [ ] Expand endpoint tests and review generated OpenAPI contract.

## B3 — Discovery

- [ ] Display active approved listings only.
- [ ] Implement search and category filtering.
- [ ] Implement listing detail pages.
- [ ] Add pagination and allowlisted sorting.
- [ ] Display separate authenticity, availability, and risk information.
- [ ] Add featured resources and educational pages.

## B4 — Submissions and moderation

- [ ] Build authenticated submission form.
- [ ] Add duplicate detection and rate limiting.
- [ ] Build moderation queue and detail view.
- [ ] Implement approve, reject, request-changes, suspend, restore, and archive actions.
- [ ] Record moderator identity, reason, and timestamp.
- [ ] Test direct API authorization and data isolation.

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
