# Authenticated staging acceptance tests

The `Authenticated staging acceptance` GitHub Actions workflow signs in with the dedicated submitter and moderator test accounts and checks the live staging app/API.

## Required GitHub configuration

Repository **Variables**:
- `DIRECTORY_STAGING_BASE_URL` — staging web app origin, e.g. `https://konam-directory-auth-test-web.onrender.com`.
- `DIRECTORY_STAGING_API_URL` — staging API origin, e.g. `https://konam-directory-auth-test-api2.onrender.com`.

Repository **Actions secrets**:
- `DIRECTORY_SUPABASE_URL` — Supabase project URL.
- `DIRECTORY_SUPABASE_ANON_KEY` — public anon/publishable key (never use a service-role key).
- `DIRECTORY_SUBMITTER_EMAIL` and `DIRECTORY_SUBMITTER_PASSWORD` — dedicated staging submitter account.
- `DIRECTORY_MODERATOR_EMAIL` and `DIRECTORY_MODERATOR_PASSWORD` — dedicated staging moderator account.

Use dedicated non-production test accounts. Do not reuse personal credentials. Passwords and tokens are never printed by the test. The workflow is read-only: it does not create submissions, change roles, write to Supabase, or enable submissions.

## What it verifies

- Both accounts authenticate through the real staging login route and Supabase Auth, and their database profile roles are verified as `submitter` and `moderator`.
- Both authenticated users can load the contributor workspace.
- The submission workflow remains closed while `DIRECTORY_SUBMISSIONS_ENABLED=false`.
- The two accounts query the submissions table directly with their own Supabase access tokens; row-level security must return disjoint private submission IDs. This checks ownership without enabling the application submission feature or creating data. The app's authenticated workspace pages are also checked for cross-account leakage.

The workflow runs manually and on weekday schedule. It is deliberately separate from the regular PR CI because it requires credentials and a live staging deployment. Run it after each staging deployment and before accepting a milestone. Extend the script with moderator-only review and risk-report checks when those B5 routes are deployed.

## Run

Open **Actions → Authenticated staging acceptance → Run workflow**. A missing variable/secret or failed assertion causes the run to fail; the regular CI does not silently claim staging acceptance.
