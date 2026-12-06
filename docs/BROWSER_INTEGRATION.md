# Konam Browse Integration Contract

## Purpose

Allow a visitor to explicitly open an approved or unverified directory listing in Konam Browse on Android, while keeping all Tor traffic and browser security controls inside Konam Browse.

## Non-negotiable constraints

- The directory does not proxy or fetch the onion destination.
- The directory does not silently redirect visitors.
- The user must explicitly select the open action.
- The browser must retain its Tor protections and security settings.
- The destination is validated before the handoff.
- Unverified and disputed listings receive a clear warning.
- The directory must not downgrade to an ordinary browser for onion addresses.

## Proposed handoff

A provisional Android intent/deep-link contract will be agreed with the Konam Browse implementation. A custom URI such as konam://open?url=... is only a placeholder and must not be treated as finalized until the browser's Android manifest, intent filters, and input handling are implemented and tested.

Prefer a platform-appropriate Android intent with a narrowly defined destination extra, or a verified app link where suitable. The receiving browser must parse and validate the destination independently; it must not trust the directory's validation.

## User flow

1. User opens a listing detail page.
2. UI presents the destination and its authenticity, availability, and risk states.
3. User selects Open in Konam Browse.
4. UI explains if the listing is unverified or disputed.
5. Android resolves the explicit handoff.
6. Konam Browse validates the address again and opens it within its Tor-enabled context.
7. If Konam Browse is unavailable, show an explanatory message and do not automatically open another browser.

## Required tests

- Valid v3 address accepted.
- Invalid address rejected.
- Non-onion URL rejected by the onion handoff handler.
- Encoded separators and malformed query strings handled safely.
- No implicit redirect.
- No external browser downgrade.
- Unverified/disputed warning is visible.
- Browser-side validation is independent of directory-side validation.

## Coordination

The final scheme, intent action, package identifier, and Android manifest configuration must be aligned with the actual Konam Browse repository before implementation.
