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
- Accept only checksum-valid v3 onion hostnames.
- Do not resolve or fetch submitted addresses from the server.
- Store external evidence references as inert data; do not automatically retrieve them.
- Apply output encoding and sanitization to all user-controlled text.

### Authentication and authorization
- Validate Supabase access tokens through the configured Supabase Auth /user endpoint.
- Read the current role from public.profiles with the caller JWT; never trust client-supplied IDs or auth metadata roles.
- Forward the caller JWT and public anon key to PostgREST so PostgreSQL RLS remains authoritative.
- Deny by default; no service-role key is used in this API path.
- Authenticated users cannot directly update submissions.
- The database moderation function independently checks auth.uid() and the current database role.

### Atomic moderation
- Lock the target submission row and require PENDING_REVIEW.
- Accept only APPROVED or REJECTED and require a meaningful reason.
- On approval, create the active listing with authenticity UNVERIFIED and availability UNKNOWN.
- Insert the audit record in the same database transaction as the decision.
- A failure in listing creation or audit insertion rolls back the entire decision.
- Repeated decisions are rejected.
- Test moderator and submitter access directly at API and PostgreSQL levels.

### Abuse prevention
- Rate-limit and size-limit requests.
- Add duplicate detection and moderation queues.
- Provide report triage and escalation.
- Do not publish unreviewed submissions.
- Avoid public exposure of reporter identity.

### Privacy
- Minimize personal data; do not collect or infer Tor browsing history.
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
Before public release, complete threat modeling, SSRF regression tests, input validation tests, dependency review, privacy review, backup/recovery planning, and a documented incident-response process.
