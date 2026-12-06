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

Record reviewer, date, evidence summary, public references where safe, outcome, and next review date. Do not store sensitive whistleblower identities, private communications, or unnecessary personal data.

## Availability is separate

Availability status describes a limited technical observation at a stated time:
- UNKNOWN
- AVAILABLE
- UNAVAILABLE
- CHECK_FAILED

A failed check may reflect temporary network conditions. A successful check does not establish legitimacy.

## Risk is separate

Risk status communicates known reports and review state:
- NO_KNOWN_CONCERNS_REPORTED
- CAUTION
- HIGH_RISK
- UNDER_INVESTIGATION

Use cautious wording. Do not display a green shield or equivalent guarantee merely because no reports are known.

## Initial operating model

B0 and the first MVP use human-led review. Automated onion crawling and automated trust decisions are out of scope. Any later automated availability check requires a separate threat model, abuse analysis, safe egress design, and explicit approval.
