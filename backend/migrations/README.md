# Database migrations

These SQL files are **review artifacts only**. They are not automatically applied by CI.

## Target

The initial migration targets Supabase PostgreSQL because the schema references `auth.users` and `auth.uid()`. It creates application objects in the `public` schema and a restricted `private` helper schema.

## Safety and review notes

- Do not run these migrations against production or any hosted project without separate explicit approval.
- No Supabase project is connected or modified by this repository change.
- CI executes migrations against an ephemeral PostgreSQL 16 service with a minimal test-only Supabase Auth compatibility schema. This is not a substitute for validation in a disposable Supabase project.
- Before hosted application, confirm Supabase role grants/default privileges, trigger ownership, PostgreSQL version, and RLS behavior in a disposable Supabase project.
- New auth users receive the least-privileged `submitter` role; role promotion requires a trusted administrative process.
- Public listing data is exposed through allowlisted security-invoker views and column grants. Submitters can read only their own submissions; moderator access is role-checked in PostgreSQL.
- Listings have no direct client write policy. Privileged moderation, verification, availability, and risk-triage writes pass through authenticated database functions.
- Verification evidence summaries/references, availability observations, risk allegations, reporter identities, and internal triage notes are private moderator data. They are never part of the public listing projection.
- Risk reports are allegations, not findings. Public risk status is a separate, moderator-set summary and must use cautious wording.
- Availability observations do not alter authenticity status. No automated onion crawling or fetching is introduced.
- Onion syntax and checksum validation must be enforced by the API as well as the database.

## Migration order

Apply numbered SQL files in ascending order only after review and explicit approval. Never edit an already-applied migration in a shared environment; add a new migration instead.
