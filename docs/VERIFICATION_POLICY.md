# Verification Policy

## Core rule

Verification is an evidence-based statement about authenticity or ownership. It is not a guarantee that a service is safe, lawful, secure, available, or free from compromise.

## Evidence hierarchy

Stronger evidence may include:
1. An onion address published by the organization's established official website or a previously trusted official channel.
2. A cryptographically signed statement or key continuity evidence published through a trusted channel.
3. A confirmation through an independently established organizational contact channel.
4. Multiple independent reputable references that consistently identify the same address.

A claim made only on the onion service itself is not independent proof of ownership.

## Outcomes

- VERIFIED: credible independent evidence supports the claimed identity or ownership.
- UNVERIFIED: evidence is absent or insufficient.
- DISPUTED: credible evidence conflicts or impersonation is suspected.

## Review record

Every decision records the reviewer, date, evidence summary, safe evidence reference, outcome, and optional next review date. Keep private source identities, sensitive communications, and unnecessary personal data out of evidence summaries and references.

## Availability is separate

Availability status describes a limited human-recorded technical observation at a stated time:
- UNKNOWN
- AVAILABLE
- UNAVAILABLE
- CHECK_FAILED

A failed check may reflect temporary network conditions. A successful check does not establish legitimacy. Recording availability never changes authenticity.

## Risk is separate

Risk status communicates a cautious, moderator-reviewed summary:
- NO_KNOWN_CONCERNS_REPORTED
- CAUTION
- HIGH_RISK
- UNDER_INVESTIGATION

NO_KNOWN_CONCERNS_REPORTED is not a safety rating or guarantee. Individual reports remain private allegations until assessed; do not display a reporter's description as an established fact. Risk reports retain private reporter identity, details, severity, assignment, internal notes, and triage history. Moderators may triage, escalate, resolve, or dismiss a report with an audit record.

## Public explanations

- VERIFIED: "Available evidence supports the listed identity. This is not a safety guarantee."
- UNVERIFIED: "The listed identity has not been independently established."
- DISPUTED: "Conflicting evidence or an identity concern is under review."
- AVAILABLE: "A check observed a response at the time shown; this does not establish safety or authenticity."
- UNAVAILABLE: "A check did not observe a response at the time shown; this may be temporary."
- CHECK_FAILED: "The check could not complete; no conclusion about the service can be drawn."
- NO_KNOWN_CONCERNS_REPORTED: "No concerns are currently reflected in the directory's reviewed risk status. This does not mean risk-free."

## Initial operating model

B0 and the first MVP use human-led review. Automated onion crawling and automated trust decisions are out of scope. Any later automated availability check requires a separate threat model, abuse analysis, safe egress design, and explicit approval.
