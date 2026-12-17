# Konam Directory

A curated directory of legitimate Tor onion services and privacy-oriented public-interest resources. The directory provides information and explicit browser handoff; it is not a Tor gateway, proxy, or crawler.

## Frontend

The web application uses **Next.js App Router**, **React**, and **TypeScript**. npm is the package manager.

### Requirements
- Node.js 20.9 or newer
- npm 10 or newer

### Local development
```bash
npm install
npm run dev
```
Open http://localhost:3000.

### Public API configuration

Set `DIRECTORY_API_URL` in the frontend hosting environment to the base URL of the FastAPI service, for example `https://your-api-service.example` (do not include `/api/v1`). The variable is server-side only; it is not exposed to browser JavaScript. If it is unset or the API is unavailable, the site displays an unavailable/empty state rather than invented sample listings.

The website loads public categories and approved listings server-side. Search, category filtering, pagination, and listing details use only the public API. The frontend never calls onion destinations, fetches evidence URLs, or automatically redirects visitors.

### Validation
```bash
npm run lint
npm run typecheck
npm test
npm run build
```

## Backend

The FastAPI application is in `backend/`. Public routes include:
- `GET /api/v1/categories`
- `GET /api/v1/listings`
- `GET /api/v1/listings/{listing_id}`

The detail endpoint returns only the same allowlisted public projection as search results. Unknown, unpublished, suspended, or archived listing IDs return 404.

## Project documentation

See [docs/](docs/) for product requirements, architecture, API, security, moderation, verification, and roadmap.

## Governance

- [Project Governance](docs/governance/PROJECT_GOVERNANCE.md)
- [Inherited KONAM and KAP Policies](docs/governance/INHERITED_POLICIES.md)
