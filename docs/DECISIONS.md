# Architecture Decision Records

## ADR-001: Standalone directory product

**Status:** Accepted

Konam Directory is a separate product and repository from Konam Browse. It may integrate with the browser through a documented handoff contract, but directory availability must not be required for browser operation.

## ADR-002: Curated listings, not unrestricted crawling

**Status:** Accepted

Listings require human moderation before public publication. Unrestricted onion crawling and arbitrary server-side URL fetching are excluded from the initial architecture because of abuse, safety, privacy, and SSRF risks.

## ADR-003: Three independent trust dimensions

**Status:** Accepted

Authenticity, availability, and risk are stored and displayed independently. A technical availability result is not evidence of ownership or safety.

## ADR-004: No server-side traffic proxy

**Status:** Accepted

The directory stores metadata and hands destinations to Konam Browse only after an explicit user action. It does not proxy, fetch, or render destination traffic.

## ADR-005: Proposed technology stack

**Status:** Proposed; validate during B1/B2

Next.js/TypeScript, FastAPI, PostgreSQL/Supabase, GitHub Actions, and Render are candidate technologies. Validate operational constraints and free-tier suitability before creating hosted resources.

## ADR-006: Human-led initial verification

**Status:** Accepted

Initial authenticity review is human-led and evidence-recorded. AI may assist classification or summarize evidence later but cannot approve listings or certify safety.
