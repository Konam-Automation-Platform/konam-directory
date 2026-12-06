# Security Policy

## Scope

This project handles public directory metadata, user submissions, moderation records, and links to third-party services. Security reports are welcome for vulnerabilities in this repository and its deployed components when they exist.

## Reporting

Please do not publish exploitable vulnerabilities, credentials, personal data, or private moderation information in public issues. Use GitHub's private vulnerability reporting feature if enabled for this repository. If it is unavailable, contact the repository maintainers through a private channel listed in the organization profile.

Include:
- Affected component and version or commit.
- Impact and realistic attack scenario.
- Minimal reproduction steps or proof of concept.
- Any suggested mitigation.

Do not access, modify, or disclose data belonging to other users while researching a report.

## Security design requirements

- No arbitrary server-side URL fetching or open proxy behavior.
- Validate onion address syntax and reject malformed or unsupported forms.
- Treat submitted descriptions, URLs, and evidence as untrusted.
- Enforce authorization on the server for every privileged action.
- Protect private moderator notes and submitter information.
- Rate-limit authentication, submissions, reports, and search endpoints as appropriate.
- Keep secrets out of source control and logs.
- Record privileged moderation actions in an audit trail.
- Avoid third-party tracking and cross-product browsing-history collection.

## Supported versions

During the foundation stage, there are no production releases. Security fixes will target the active development branch. A supported-version policy will be published before the first public release.
