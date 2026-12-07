# Konam Directory

A curated directory of legitimate Tor onion services and privacy-oriented public-interest resources. The directory provides information and explicit browser handoff; it is not a Tor gateway, proxy, or crawler.

## Frontend foundation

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

### Validation
```bash
npm run lint
npm run typecheck
npm run build
```

The current frontend is a UI foundation only. It contains no live onion destinations, public listing data, account collection, or production API integration.

## Project documentation
See [docs/](docs/) for product requirements, architecture, API, security, moderation, verification, and roadmap.
