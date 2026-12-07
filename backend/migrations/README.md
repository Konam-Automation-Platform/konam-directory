# Database migrations

These SQL files are **review artifacts only**. They are not automatically applied by CI.

## Target

The initial migration targets Supabase PostgreSQL because the schema references `auth.users` and `auth.uid()`. It creates application objects in the `public` schema and a restricted `private` helper schema.

## Safety and review notes

- Do not run these migrations against production or any hosted project without separate explicit approval.
- No Supabase project is connected or modified by this repository change.
- CI currently performs static security-regression checks on the SQL. It does not claim to execute the migration against a live PostgreSQL instance.
- Before any application, validate the migration against a disposable local/test PostgreSQL database with the Supabase auth schema available.
- Confirm Supabase role grants, default privileges, PostgreSQL version (security-invoker views require PostgreSQL 15+), trigger ownership, and RLS behavior in that test environment.
- Role assignment is intentionally not exposed to users. New auth users receive the `submitter` role; role promotion requires a trusted administrative process.
- Public listing data is exposed through allowlisted security-invoker views and column grants. Submitters can read only their own submissions; moderator access is role-checked in PostgreSQL.
- Listings have no direct client write policy. Moderation/audit writes must pass through trusted server-side operations.
- Onion syntax and checksum validation must be enforced by the API as well as the database's format constraint.

## Migration order

Apply numbered SQL files in ascending order only after review and explicit approval. Never edit an already-applied migration in a shared environment; add a new migration instead.
