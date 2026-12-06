# Contributing

Thank you for considering a contribution to Konam Directory.

## Before contributing

- Read the product requirements, security model, moderation policy, and verification policy.
- Open an issue before large changes so scope and safety implications can be discussed.
- Keep changes focused and document meaningful decisions.
- Never submit real private credentials, personal data, or unreviewed onion destinations as test fixtures.

## Development principles

- Preserve the distinction between authenticity, availability, and risk.
- Do not add arbitrary server-side URL fetching, proxying, or unrestricted onion crawling.
- Do not weaken Tor Browser protections in Konam Browse integration.
- Do not introduce trackers or collect browser history.
- Treat user-submitted descriptions and links as untrusted input.
- Keep authorization on the server and test it.

## Pull requests

A pull request should include:
- A concise problem statement and solution.
- Relevant tests and documentation.
- Security and privacy impact notes where applicable.
- Screenshots for meaningful UI changes, when practical.
- Confirmation that CI passes.

Do not include secrets in commits, logs, screenshots, or issue reports.

## License

By intentionally submitting a contribution for inclusion, you agree that it is provided under the Apache License 2.0, subject to any separate written agreement.
