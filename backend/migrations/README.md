# Database migrations

These SQL files are **review artifacts only**. They are not automatically applied by CI.

## Target

The initial migration targets Supabase PostgreSQL because the schema references `auth.users` and `auth.uid()`. It creates application objects in the `public` schema and a restricted `private` helper schema.

## Safety and review notes

- Do not run these migrations against production or any hosted project without separate explicit approval.
- No Supabase project is connected or modified by this repository change.
- CI executes the migration against an ephemeral PostgreSQL 16 service with a minimal test-only Supabase Auth compatibility schema. It checks core RLS and privilege behavior; this is not a substitute for validation in a disposable Supabase project.
- The CI Auth schema and JWT-subject function are test fixtures only. No Supabase project, hosted database, or production secret is connected or modified.
- Before any hosted application, separately confirm Supabase role grants/default privileges, trigger ownership, PostgreSQL version (security-invoker views require PostgreSQL 15+), and RLS behavior in a disposable Supabase project.
- Role assignment is intentionally not exposed to users. New auth users receive the `submitter` role; role promotion requires a trusted administrative process.
- Public listing data is exposed through allowlisted security-invoker views and column grants. Submitters can read only their own submissions; moderator access is role-checked in PostgreSQL.
- Listings have no direct client write policy. Moderation/audit writes must pass through trusted server-side operations.
- Onion syntax and checksum validation must be enforced by the API as well as the database's format constraint.

## Migration order

Apply numbered SQL files in ascending order only after review and explicit approval. Never edit an already-applied migration in a shared environment; add a new migration instead.
