# Product Requirements — Konam Directory

## 1. Purpose

Konam Directory is a public, curated discovery and information service for legitimate Tor onion services. It is a standalone product and a companion to Konam Browse. Its primary value is helping visitors discover useful resources with context, transparent review status, and clear risk information.

## 2. Product goals

1. Make approved listings discoverable through search and categories.
2. Explain each service's stated purpose and ownership claims.
3. Distinguish authenticity review from technical availability and risk reports.
4. Provide accountable community submission and reporting workflows.
5. Provide a safe, explicit handoff to Konam Browse on supported devices.
6. Offer a documented, read-only public API for approved directory data.
7. Operate with privacy-conscious defaults and low-cost infrastructure.

## 3. Non-goals

- Acting as a Tor gateway, relay, proxy, VPN, or hosting provider.
- Fetching, proxying, or rendering arbitrary onion destinations on behalf of visitors.
- Building an unrestricted crawler or automatically indexing the dark web.
- Listing or facilitating criminal marketplaces, stolen credentials, malware distribution, exploitation, or other harmful services.
- Guaranteeing that a listing or destination is safe.
- Collecting users' Konam Browse history or correlating directory activity with browser activity.
- Automatically approving listings or allowing AI systems to make final trust decisions.

## 4. Users and roles

- **Visitor:** Browse public approved listings and educational content without an account.
- **Registered submitter:** Submit a proposed listing and track its moderation status.
- **Moderator:** Review submissions, evidence, reports, and listing changes.
- **Administrator:** Manage roles, categories, policy settings, and moderation operations.
- **API consumer:** Retrieve public approved listing data under published usage limits.

Role assignment and administrative actions must be server-authorized. Hiding controls in the user interface is not authorization.

## 5. Core user journeys

### Discover a service
A visitor opens the directory, searches or filters by category, opens a listing detail page, reads its description and review information, and chooses whether to continue.

### Submit a service
A registered submitter provides a service name, valid v3 onion address, description, category, and supporting public references. The submission enters PENDING_REVIEW and is not publicly discoverable until approved.

### Report a listing
A visitor submits a report with a reason and optional supporting information. Reports are rate-limited and routed to moderation. A report is an allegation, not proof.

### Moderate a listing
A moderator reviews the listing, source evidence, reports, and policy compliance. The moderator records a decision and reason. High-impact actions are audit logged.

### Open in Konam Browse
On a supported Android device, a visitor explicitly chooses the open action. The directory hands the validated address to Konam Browse through a documented integration contract. No automatic redirect is permitted.

## 6. Initial categories

- Privacy and cybersecurity
- News and journalism
- Human rights
- Whistleblowing
- Education and research
- Search engines
- Privacy-focused communication
- Cryptography
- Forums and communities
- Official organizational services

Categories are organizational labels, not endorsements.

## 7. Listing requirements

A public listing should include:
- Stable listing identifier.
- Service name and concise description.
- Validated v3 onion address.
- Category.
- Claimed operator or organization, if known.
- Public evidence/source references, where available.
- Separate authenticity, availability, and risk states.
- Submission and review timestamps.
- Last availability-check timestamp, if a check was performed.
- User-facing safety notice.

Private moderator notes and submitter personal information must never be included in public API responses.

## 8. Trust dimensions

**Authenticity:** VERIFIED, UNVERIFIED, or DISPUTED.

**Availability:** UNKNOWN, AVAILABLE, UNAVAILABLE, or CHECK_FAILED.

**Risk:** NO_KNOWN_CONCERNS_REPORTED, CAUTION, HIGH_RISK, or UNDER_INVESTIGATION.

These are separate fields. A successful connection check does not establish authenticity or safety. The phrase NO_KNOWN_CONCERNS_REPORTED must not be shortened to a safety guarantee.

## 9. Functional requirements

- Public browsing without account creation.
- Search by service name, description, category, and approved keywords.
- Category filtering, pagination, and listing detail pages.
- Visible status definitions and review dates.
- Account-protected submissions.
- Moderator approval, rejection, suspension, restoration, and archival.
- User reporting with moderation workflow.
- Audit trail for privileged actions.
- Secure API with documented schemas and rate limits.
- Explicit Konam Browse handoff and safe unsupported-device fallback.
- Accessible responsive interface, including Android-sized screens.

## 10. MVP acceptance criteria

- Visitors can browse and search approved listings without signing in.
- Only approved listings are publicly exposed.
- Onion addresses are validated as v3 addresses at submission and persistence boundaries.
- Authenticity, availability, and risk are represented independently.
- Submission and reporting endpoints are protected against abuse.
- Moderator actions require server-side authorization and are audit logged.
- Private fields are excluded from public responses.
- Arbitrary server-side URL fetching is absent.
- Konam Browse handoff requires explicit user action.
- Automated tests cover validation, permissions, and public/private data boundaries.
- CI passes before a release candidate is proposed.

## 11. Product analytics and privacy

Use aggregate operational metrics only where possible. Do not record onion destinations visited in Konam Browse, browsing histories, or cross-product identifiers. Avoid third-party advertising trackers. Publish a privacy notice before collecting account or submission data.

## 12. Release boundaries

B0 is documentation and repository foundation only. No production deployment, public listing publication, paid infrastructure, automated onion scanning, or production database migration is authorized by this document.
