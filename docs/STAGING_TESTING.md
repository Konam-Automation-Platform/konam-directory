# Authenticated staging acceptance tests

The repository includes a read-only authenticated acceptance suite for the staging web app, FastAPI service, Supabase Auth, and PostgreSQL row-level security.

## What it verifies

- Both dedicated staging accounts can sign in through the real web login form.
- Supabase confirms each account's identity and expected `submitter` / `moderator` role.
- The submitter workspace loads and the submission feature gate remains closed while configured off.
- Authenticated database reads enforce submitter ownership; moderator access includes the submitter's permitted rows.
- Anonymous users cannot read private submissions.
- API feature-gate and moderator-role boundaries match the configured staging state.

The suite is intentionally read-only. It does not create submissions, change roles, modify records, toggle feature flags, or apply migrations. If the submitter has no existing rows, the ownership assertion is necessarily evaluated against an empty result set and the run reports that limitation.

## GitHub Actions secrets

Add these repository Actions secrets in **Settings → Secrets and variables → Actions**:

| Secret | Value |
|---|---|
| `STAGING_WEB_URL` | Staging frontend URL |
| `STAGING_API_URL` | Staging API base URL |
| `STAGING_SUPABASE_URL` | Staging Supabase project URL |
| `STAGING_SUPABASE_ANON_KEY` | Supabase anon/publishable key for that staging project |
| `STAGING_SUBMITTER_EMAIL` | Dedicated staging submitter account email |
| `STAGING_SUBMITTER_PASSWORD` | Password for that staging submitter account |
| `STAGING_MODERATOR_EMAIL` | Dedicated staging moderator account email |
| `STAGING_MODERATOR_PASSWORD` | Password for that staging moderator account |

Use dedicated non-production accounts only. Do not use a service-role key. Secrets are consumed only by the manually dispatched workflow and are never printed.

## Run the suite

1. Open the repository's **Actions** tab.
2. Select **Authenticated staging acceptance**.
3. Choose the branch containing the test suite.
4. Select **Run workflow**.

The workflow is manual-dispatch only so secrets are not exposed to untrusted pull-request code. Run it after each staging deployment and before accepting a milestone.

## Feature-flag transition

The workflow currently sets `EXPECT_SUBMISSIONS_CLOSED=true`, matching the current B4 staging configuration. When a later milestone is approved for staging with submissions enabled, update this workflow setting to `false` in the same reviewed change. The suite will then require the submitter's own-submissions API and moderator queue API to work, while continuing to require submitter denial from moderator-only API routes.

## Safety boundary

These checks do not enable `DIRECTORY_SUBMISSIONS_ENABLED`. Changing that staging setting, creating test submissions, applying hosted migrations, or using production accounts remains a separate explicitly approved operation.
