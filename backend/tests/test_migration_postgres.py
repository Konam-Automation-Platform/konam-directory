"""Execute both review migrations against an ephemeral PostgreSQL/Supabase-auth fixture.

The CI job supplies DATABASE_URL. This test never targets a hosted Supabase project.
"""
import base64
import hashlib
import os
from uuid import uuid4

import psycopg
import pytest

DATABASE_URL = os.getenv("DATABASE_URL")


def make_onion(label: str) -> str:
    """Create a deterministic, checksum-valid Tor v3 address for integration tests."""
    public_key = hashlib.sha256(label.encode("utf-8")).digest()
    version = b"\x03"
    checksum = hashlib.sha3_256(b".onion checksum" + public_key + version).digest()[:2]
    return base64.b32encode(public_key + checksum + version).decode("ascii").lower() + ".onion"


pytestmark = pytest.mark.skipif(not DATABASE_URL, reason="DATABASE_URL is only set in CI")


@pytest.fixture(scope="module")
def migrated_database():
    with psycopg.connect(DATABASE_URL, autocommit=True) as conn:
        conn.execute("""
            do $$ begin
                if not exists (select 1 from pg_roles where rolname = 'anon') then
                    create role anon nologin;
                end if;
                if not exists (select 1 from pg_roles where rolname = 'authenticated') then
                    create role authenticated nologin;
                end if;
            end $$;
        """)
        # Match the common Supabase layout: pgcrypto is installed in extensions.
        conn.execute("create schema extensions")
        conn.execute("create extension if not exists pgcrypto with schema extensions")
        conn.execute("create schema auth")
        conn.execute("create table auth.users (id uuid primary key, raw_user_meta_data jsonb not null default '{}'::jsonb)")
        conn.execute("""
            create function auth.uid() returns uuid
            language sql stable
            as $$
                select nullif(current_setting('request.jwt.claim.sub', true), '')::uuid
            $$
        """)
        conn.execute("grant usage on schema auth to anon, authenticated")
        conn.execute("grant execute on function auth.uid() to anon, authenticated")

        migration_dir = os.path.join(os.path.dirname(__file__), "..", "migrations")
        for filename in ("0001_initial_schema.sql", "0002_secure_moderation.sql", "0003_submission_abuse_controls.sql", "0004_tor_v3_checksum_validation.sql", "0005_verification_risk_reporting.sql"):
            with open(os.path.join(migration_dir, filename), encoding="utf-8") as sql_file:
                conn.execute(sql_file.read())

        user_a, user_b, moderator = uuid4(), uuid4(), uuid4()
        category = uuid4()
        inactive_category = uuid4()
        conn.execute(
            "insert into auth.users (id, raw_user_meta_data) values (%s, %s), (%s, %s), (%s, %s)",
            (user_a, '{"display_name":"Submitter A","role":"administrator"}',
             user_b, '{"display_name":"Submitter B"}',
             moderator, '{"display_name":"Moderator","role":"administrator"}'),
        )
        conn.execute("update public.profiles set role = 'moderator' where id = %s", (moderator,))
        conn.execute(
            """insert into public.categories (id, slug, name, description)
               values (%s, 'privacy-tools', 'Privacy Tools', 'Public category')""",
            (category,),
        )
        conn.execute(
            """insert into public.categories (id, slug, name, description, is_active)
               values (%s, 'inactive-category', 'Inactive Category', 'Not available for submissions', false)""",
            (inactive_category,),
        )
        active_id = uuid4()
        conn.execute(
            """insert into public.listings
               (id, category_id, name, onion_address, description, publication_status)
               values (%s, %s, 'Active listing', %s, 'Public description', 'ACTIVE')""",
            (active_id, category, make_onion("active-listing")),
        )
        submission_a, submission_b, duplicate_submission = uuid4(), uuid4(), uuid4()
        conn.execute(
            """insert into public.submissions
               (id, submitter_id, proposed_name, proposed_onion_address,
                proposed_description, category_id, evidence_reference)
               values
               (%s, %s, 'A submission', %s, 'Private submission A', %s, 'https://evidence.example/a'),
               (%s, %s, 'B submission', %s, 'Private submission B', %s, null),
               (%s, %s, 'Duplicate address submission', %s, 'Must fail atomically', %s, null)""",
            (submission_a, user_a, make_onion("submission-a"), category,
             submission_b, user_b, make_onion("submission-b"), category,
             duplicate_submission, user_b, make_onion("active-listing"), category),
        )
    return {
        "user_a": user_a, "user_b": user_b, "moderator": moderator,
        "active_id": active_id, "submission_a": submission_a,
        "submission_b": submission_b, "duplicate_submission": duplicate_submission,
        "category": category, "inactive_category": inactive_category,
    }


def test_migration_executes_and_signup_role_cannot_be_self_assigned(migrated_database):
    with psycopg.connect(DATABASE_URL) as conn:
        role = conn.execute(
            "select role::text from public.profiles where id = %s",
            (migrated_database["user_a"],),
        ).fetchone()[0]
        assert role == "submitter"


def test_anon_sees_only_active_allowlisted_listing_projection(migrated_database):
    with psycopg.connect(DATABASE_URL) as conn:
        conn.execute("set role anon")
        rows = conn.execute("select name from public.public_listings").fetchall()
        assert rows == [("Active listing",)]
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            with conn.transaction():
                conn.execute("select * from public.listings")


def test_submitter_reads_only_own_submission_and_cannot_write_listings(migrated_database):
    with psycopg.connect(DATABASE_URL) as conn:
        conn.execute("set role authenticated")
        conn.execute("select set_config('request.jwt.claim.sub', %s, false)", (str(migrated_database["user_a"]),))
        rows = conn.execute("select proposed_name from public.submissions").fetchall()
        assert rows == [("A submission",)]
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            with conn.transaction():
                conn.execute(
                    """insert into public.listings
                       (category_id, name, onion_address, description)
                       select id, 'Injected', %s, 'No direct writes' from public.categories limit 1""",
                    ("e" * 56 + ".onion",),
                )
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            with conn.transaction():
                conn.execute(
                    """insert into public.submissions
                       (submitter_id, proposed_name, proposed_onion_address, proposed_description, category_id)
                       values (%s, 'Direct write', %s, 'Must use protected RPC', %s)""",
                    (migrated_database["user_a"], "j" * 56 + ".onion", migrated_database["category"]),
                )
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            with conn.transaction():
                conn.execute(
                    "update public.profiles set role = 'administrator' where id = %s",
                    (migrated_database["user_a"],),
                )
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            with conn.transaction():
                conn.execute(
                    "update public.submissions set status = 'APPROVED' where id = %s",
                    (migrated_database["submission_a"],),
                )


def test_second_submitter_cannot_read_first_submitters_submission(migrated_database):
    with psycopg.connect(DATABASE_URL) as conn:
        conn.execute("set role authenticated")
        conn.execute("select set_config('request.jwt.claim.sub', %s, false)", (str(migrated_database["user_b"]),))
        rows = conn.execute("select proposed_name from public.submissions order by proposed_name").fetchall()
        assert rows == [("B submission",), ("Duplicate address submission",)]


def test_submitter_cannot_execute_moderation_decision(migrated_database):
    with psycopg.connect(DATABASE_URL) as conn:
        conn.execute("set role authenticated")
        conn.execute("select set_config('request.jwt.claim.sub', %s, false)", (str(migrated_database["user_a"]),))
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            with conn.transaction():
                conn.execute(
                    "select * from public.moderate_submission(%s, 'APPROVED', 'Not authorized')",
                    (migrated_database["submission_a"],),
                )


def test_moderator_approval_creates_listing_and_audit_atomically(migrated_database):
    with psycopg.connect(DATABASE_URL) as conn:
        conn.execute("set role authenticated")
        conn.execute("select set_config('request.jwt.claim.sub', %s, false)", (str(migrated_database["moderator"]),))
        result = conn.execute(
            "select status::text, moderator_reason from public.moderate_submission(%s, 'APPROVED', 'Evidence reviewed and accepted')",
            (migrated_database["submission_a"],),
        ).fetchone()
        assert result == ("APPROVED", "Evidence reviewed and accepted")

    with psycopg.connect(DATABASE_URL) as conn:
        status = conn.execute(
            "select status::text from public.submissions where id = %s",
            (migrated_database["submission_a"],),
        ).fetchone()[0]
        audit = conn.execute(
            "select action, reason from public.moderation_actions where target_id = %s",
            (migrated_database["submission_a"],),
        ).fetchone()
        listing = conn.execute(
            "select publication_status::text from public.listings where onion_address = %s",
            (make_onion("submission-a"),),
        ).fetchone()[0]
        assert status == "APPROVED"
        assert audit == ("SUBMISSION_APPROVED", "Evidence reviewed and accepted")
        assert listing == "ACTIVE"


def test_moderator_can_read_pending_queue_but_submitter_cannot_read_others(migrated_database):
    with psycopg.connect(DATABASE_URL) as conn:
        conn.execute("set role authenticated")
        conn.execute("select set_config('request.jwt.claim.sub', %s, false)", (str(migrated_database["moderator"]),))
        assert conn.execute(
            "select count(*) from public.submissions where status = 'PENDING_REVIEW' and id = %s",
            (migrated_database["submission_b"],),
        ).fetchone()[0] == 1


def test_approval_constraint_failure_rolls_back_decision_and_audit(migrated_database):
    with psycopg.connect(DATABASE_URL) as conn:
        conn.execute("set role authenticated")
        conn.execute("select set_config('request.jwt.claim.sub', %s, false)", (str(migrated_database["moderator"]),))
        with pytest.raises(psycopg.errors.UniqueViolation):
            with conn.transaction():
                conn.execute(
                    "select * from public.moderate_submission(%s, 'APPROVED', 'Reviewed duplicate address')",
                    (migrated_database["duplicate_submission"],),
                )

    with psycopg.connect(DATABASE_URL) as conn:
        state = conn.execute(
            "select status::text, moderator_id, decided_at from public.submissions where id = %s",
            (migrated_database["duplicate_submission"],),
        ).fetchone()
        audit_count = conn.execute(
            "select count(*) from public.moderation_actions where target_id = %s",
            (migrated_database["duplicate_submission"],),
        ).fetchone()[0]
        assert state == ("PENDING_REVIEW", None, None)
        assert audit_count == 0


def test_moderator_can_reject_with_audited_reason(migrated_database):
    with psycopg.connect(DATABASE_URL) as conn:
        conn.execute("set role authenticated")
        conn.execute("select set_config('request.jwt.claim.sub', %s, false)", (str(migrated_database["moderator"]),))
        result = conn.execute(
            "select status::text, moderator_reason from public.moderate_submission(%s, 'REJECTED', 'Insufficient evidence')",
            (migrated_database["submission_b"],),
        ).fetchone()
        assert result == ("REJECTED", "Insufficient evidence")

    with psycopg.connect(DATABASE_URL) as conn:
        assert conn.execute(
            "select action from public.moderation_actions where target_id = %s",
            (migrated_database["submission_b"],),
        ).fetchone()[0] == "SUBMISSION_REJECTED"
        assert conn.execute(
            "select count(*) from public.listings where onion_address = %s",
            (make_onion("submission-b"),),
        ).fetchone()[0] == 0


def test_submission_function_rejects_invalid_v3_checksum(migrated_database):
    valid_address = make_onion("checksum-validation")
    replacement = "a" if valid_address[0] != "a" else "b"
    invalid_address = replacement + valid_address[1:]
    with psycopg.connect(DATABASE_URL) as conn:
        conn.execute("set role authenticated")
        conn.execute("select set_config('request.jwt.claim.sub', %s, false)", (str(migrated_database["user_a"]),))
        with pytest.raises(psycopg.Error) as error:
            with conn.transaction():
                conn.execute(
                    "select * from public.submit_directory_resource(%s, %s, %s, %s, null)",
                    ("Invalid checksum", invalid_address, "Must be rejected by database checksum validation", migrated_database["category"]),
                )
        assert error.value.sqlstate == "22023"


def test_submission_function_rejects_inactive_category(migrated_database):
    with psycopg.connect(DATABASE_URL) as conn:
        conn.execute("set role authenticated")
        conn.execute("select set_config('request.jwt.claim.sub', %s, false)", (str(migrated_database["user_a"]),))
        with pytest.raises(psycopg.Error) as error:
            with conn.transaction():
                conn.execute(
                    "select * from public.submit_directory_resource(%s, %s, %s, %s, null)",
                    ("Inactive category", make_onion("inactive-category"), "Must reject inactive category", migrated_database["inactive_category"]),
                )
        assert error.value.sqlstate == "22023"


def test_submission_function_rejects_active_and_pending_duplicates(migrated_database):
    with psycopg.connect(DATABASE_URL) as conn:
        # Seed a fresh pending address because earlier moderation tests approve/reject
        # the other fixture submissions in this shared module-scoped database.
        conn.execute(
            """insert into public.submissions
               (submitter_id, proposed_name, proposed_onion_address, proposed_description, category_id)
               values (%s, 'Pending duplicate fixture', %s, 'Still pending', %s)""",
            (migrated_database["user_b"], make_onion("pending-duplicate"), migrated_database["category"]),
        )
        conn.execute("set role authenticated")
        conn.execute("select set_config('request.jwt.claim.sub', %s, false)", (str(migrated_database["user_a"]),))
        with pytest.raises(psycopg.Error) as active_error:
            with conn.transaction():
                conn.execute(
                    "select * from public.submit_directory_resource(%s, %s, %s, %s, null)",
                    ("Duplicate active", make_onion("active-listing"), "Duplicate active listing", migrated_database["category"]),
                )
        assert active_error.value.sqlstate == "23505"

        with pytest.raises(psycopg.Error) as pending_error:
            with conn.transaction():
                conn.execute(
                    "select * from public.submit_directory_resource(%s, %s, %s, %s, null)",
                    ("Duplicate pending", make_onion("pending-duplicate"), "Duplicate pending address", migrated_database["category"]),
                )
        assert pending_error.value.sqlstate == "23505"


def test_submission_function_enforces_five_per_hour_quota(migrated_database):
    with psycopg.connect(DATABASE_URL) as conn:
        conn.execute("set role authenticated")
        conn.execute("select set_config('request.jwt.claim.sub', %s, false)", (str(migrated_database["user_a"]),))
        for index, letter in enumerate(("quota-e", "quota-f", "quota-g", "quota-h")):
            conn.execute(
                "select * from public.submit_directory_resource(%s, %s, %s, %s, null)",
                (f"Rate test {index}", make_onion(letter), "Rate limit integration test", migrated_database["category"]),
            )
        with pytest.raises(psycopg.Error) as rate_error:
            with conn.transaction():
                conn.execute(
                    "select * from public.submit_directory_resource(%s, %s, %s, %s, null)",
                    ("Rate test overflow", make_onion("quota-overflow"), "Must be rate limited", migrated_database["category"]),
                )
        assert rate_error.value.sqlstate == "PT429"


def test_verification_record_updates_authenticity_with_reviewer_and_evidence(migrated_database):
    with psycopg.connect(DATABASE_URL) as conn:
        conn.execute("set role authenticated")
        conn.execute("select set_config('request.jwt.claim.sub', %s, false)", (str(migrated_database["moderator"]),))
        result = conn.execute(
            """select outcome::text, reviewer_id
               from public.record_listing_verification(
                   %s, 'VERIFIED', 'Independent official contact and matching published key',
                   'https://official.example/identity', null
               )""",
            (migrated_database["active_id"],),
        ).fetchone()
        assert result == ("VERIFIED", migrated_database["moderator"])
    with psycopg.connect(DATABASE_URL) as conn:
        listing = conn.execute(
            "select authenticity_status::text, reviewed_by from public.listings where id = %s",
            (migrated_database["active_id"],),
        ).fetchone()
        evidence = conn.execute(
            "select outcome::text, evidence_reference, reviewer_id from public.verification_records where listing_id = %s",
            (migrated_database["active_id"],),
        ).fetchone()
        assert listing == ("VERIFIED", migrated_database["moderator"])
        assert evidence == ("VERIFIED", "https://official.example/identity", migrated_database["moderator"])


def test_availability_observation_is_separate_from_authenticity(migrated_database):
    with psycopg.connect(DATABASE_URL) as conn:
        conn.execute("set role authenticated")
        conn.execute("select set_config('request.jwt.claim.sub', %s, false)", (str(migrated_database["moderator"]),))
        conn.execute(
            "select * from public.record_availability_check(%s, 'UNAVAILABLE', 'Timed out during manual observation')",
            (migrated_database["active_id"],),
        )
    with psycopg.connect(DATABASE_URL) as conn:
        listing = conn.execute(
            "select availability_status::text, authenticity_status::text, last_checked_at from public.listings where id = %s",
            (migrated_database["active_id"],),
        ).fetchone()
        history_count = conn.execute(
            "select count(*) from public.availability_checks where listing_id = %s",
            (migrated_database["active_id"],),
        ).fetchone()[0]
        assert listing[0] == "UNAVAILABLE"
        assert listing[1] == "UNVERIFIED"
        assert listing[2] is not None
        assert history_count == 1


def test_risk_report_is_private_and_moderator_triage_is_audited(migrated_database):
    with psycopg.connect(DATABASE_URL) as conn:
        conn.execute("set role authenticated")
        conn.execute("select set_config('request.jwt.claim.sub', %s, false)", (str(migrated_database["user_a"]),))
        report_id = conn.execute(
            """select id from public.submit_risk_report(
                %s, 'impersonation', 'The service appears to impersonate an independently documented organization.'
            )"""
            ,
            (migrated_database["active_id"],),
        ).fetchone()[0]
        # Reporter cannot read private report contents or identity, even for their own report.
        assert conn.execute("select count(*) from public.risk_reports").fetchone()[0] == 0
    with psycopg.connect(DATABASE_URL) as conn:
        conn.execute("set role authenticated")
        conn.execute("select set_config('request.jwt.claim.sub', %s, false)", (str(migrated_database["moderator"]),))
        result = conn.execute(
            """select status::text, severity::text
               from public.triage_risk_report(%s, 'ESCALATED', 'HIGH', 'UNDER_INVESTIGATION', 'Conflicting identity evidence requires senior review')""",
            (report_id,),
        ).fetchone()
        assert result == ("ESCALATED", "HIGH")
    with psycopg.connect(DATABASE_URL) as conn:
        report = conn.execute(
            "select reporter_id, status::text, severity::text, internal_note from public.risk_reports where id = %s",
            (report_id,),
        ).fetchone()
        listing_risk = conn.execute(
            "select risk_status::text from public.listings where id = %s",
            (migrated_database["active_id"],),
        ).fetchone()[0]
        audit = conn.execute(
            "select action from public.moderation_actions where target_id = %s",
            (report_id,),
        ).fetchone()[0]
        assert report == (migrated_database["user_a"], "ESCALATED", "HIGH", "Conflicting identity evidence requires senior review")
        assert listing_risk == "UNDER_INVESTIGATION"
        assert audit == "RISK_REPORT_ESCALATED"



def test_risk_report_submission_is_rate_limited_per_account(migrated_database):
    with psycopg.connect(DATABASE_URL) as conn:
        conn.execute("set role authenticated")
        conn.execute("select set_config('request.jwt.claim.sub', %s, false)", (str(migrated_database["user_b"]),))
        for index in range(5):
            conn.execute(
                "select * from public.submit_risk_report(%s, 'other-concern', %s)",
                (migrated_database["active_id"], f"Report detail number {index} with enough explanatory text."),
            )
        with pytest.raises(psycopg.Error) as error:
            with conn.transaction():
                conn.execute(
                    "select * from public.submit_risk_report(%s, 'other-concern', 'A sixth report must be rate limited.')",
                    (migrated_database["active_id"],),
                )
        assert error.value.sqlstate == "PT429"
