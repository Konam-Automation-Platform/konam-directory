# Konam Directory

**Discover. Understand. Explore.**

Konam Directory is a curated discovery and information directory for legitimate Tor onion services. It helps people understand what a service claims to offer, how its listing was reviewed, when its availability was last checked, and what safety reports may apply.

The project is designed as a standalone companion to **Konam Browse**, with a documented integration contract for opening listings in that browser.

> **Status: Foundation stage (B0).** This repository currently contains project documentation and planning. It is not a live onion-service index, Tor gateway, proxy, or endorsement of any listed destination.

## Project principles

- Curated discovery, not an unrestricted link dump.
- Human-led review for listing approval and authenticity claims.
- Authenticity, availability, and risk are separate dimensions.
- No server-side proxying of visitor traffic to onion services.
- No arbitrary URL fetching or unrestricted onion crawling.
- Privacy-conscious operation and minimal collection of personal data.
- Open development, documented decisions, and security-first implementation.

## Initial scope

The first implementation milestones cover the responsive public directory, listing and category APIs, community submissions, moderation, reporting, verification records, and Android integration with Konam Browse.

The initial release will not automatically approve submissions, certify services as safe, or crawl arbitrary onion destinations.

## Documentation

- [Product requirements](docs/PRODUCT_REQUIREMENTS.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Database schema](docs/DATABASE_SCHEMA.md)
- [API specification](docs/API_SPECIFICATION.md)
- [Security model](docs/SECURITY_MODEL.md)
- [Moderation policy](docs/MODERATION_POLICY.md)
- [Verification policy](docs/VERIFICATION_POLICY.md)
- [Konam Browse integration](docs/BROWSER_INTEGRATION.md)
- [Roadmap and implementation backlog](docs/ROADMAP.md)
- [Contributing](CONTRIBUTING.md)
- [Security reporting](SECURITY.md)

## Planned technology

The proposed stack is Next.js and TypeScript for the web client, FastAPI for the API, Supabase PostgreSQL and Auth for persistence and identity, GitHub Actions for CI, and Render as a potential hosting platform. These are design choices, not deployed services. Infrastructure decisions remain subject to free-tier feasibility and explicit approval before any paid commitment.

## Development status

| Batch | Scope | Status |
|---|---|---|
| B0 | Repository foundation and documentation | In progress |
| B1 | Frontend foundation | Planned |
| B2 | Database and backend API | Planned |
| B3 | Directory discovery and search | Planned |
| B4 | Submissions and moderation | Planned |
| B5 | Verification and reporting | Planned |
| B6 | Konam Browse integration | Planned |
| B7 | Security, testing, and release readiness | Planned |

## Safety notice

A listing's presence, verification label, or successful availability check does not guarantee that a service is safe, lawful, uncompromised, or operated by the party it claims to represent. Users should independently assess destinations and follow local law. Konam Directory does not provide anonymity to visitors of the directory itself.

## License

This project is intended to be released under the Apache License 2.0. See [LICENSE](LICENSE).
