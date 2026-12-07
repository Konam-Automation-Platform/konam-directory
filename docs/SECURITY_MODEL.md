# Security Model

## Assets

- Integrity of approved listings and status metadata.
- Confidentiality of submitter account data and private moderation notes.
- Integrity of moderator and administrator privileges.
- Availability of public discovery features.
- Integrity of Konam Browse handoff behavior.
- Reputation and safety of the Konam project.

## Threat actors and abuse cases

- Malicious submitters promoting phishing, fraud, malware, or illegal services.
- Impersonators submitting fake official onion addresses.
- Spammers flooding submissions, reviews, and reports.
- Attackers exploiting URL parsing, HTML rendering, or server-side request behavior.
- Unauthorized users attempting privileged moderation actions.
- Compromised moderator accounts.
- Scrapers abusing search and public APIs.
- Supply-chain compromise of dependencies or CI workflows.

## Key controls

### Input and URL handling
- Parse and validate onion addresses using a well-tested library or carefully tested implementation.
- Accept only v3 onion hostnames for the onion-address field.
- Do not resolve or fetch submitted addresses from the server.
- Store external evidence references as inert data; do not automatically retrieve them.
- Apply output encoding and sanitization to all user-controlled text.

### Authorization
- Validate Supabase access tokens through the configured Supabase Auth `/user` endpoint; never trust client-supplied user IDs or role metadata.
- Forward the caller's JWT and the public anon key to PostgREST so PostgreSQL RLS remains authoritative; never use a service-role key in this API path.
- Enforce privileged roles on the API server and database before implementing moderation routes.
- Deny by default.
- Protect administrative role changes.
- Audit every moderation decision and privileged change.
- Test direct API access, not only UI visibility.

### Abuse prevention
- Rate-limit and size-limit requests.
- Add duplicate detection and moderation queues.
- Provide report triage and escalation.
- Do not publish unreviewed submissions.
- Avoid public exposure of reporter identity.

### Privacy
- Minimize personal data.
- Avoid third-party advertising trackers.
- Do not collect or infer Tor browsing history.
- Define retention and deletion rules before launch.
- Do not correlate directory and browser identities.

### Build and supply chain
- Pin or constrain dependencies.
- Run automated tests and dependency/security checks.
- Protect GitHub Actions permissions with least privilege.
- Do not expose secrets in workflow logs.
- Require review for changes to workflows and security-sensitive code.

## Security invariants

1. Directory servers never proxy visitor traffic to onion destinations.
2. No arbitrary server-side URL fetch functionality exists.
3. No unreviewed listing is publicly discoverable.
4. Availability does not imply authenticity or safety.
5. Private moderation data is not returned by public endpoints.
6. Konam Browse security protections are not weakened for convenience.

## Release gate

Before public release, complete threat modeling, authorization tests, SSRF regression tests, input validation tests, dependency review, privacy review, backup/recovery planning, and a documented incident-response process.
