"""Execute the review migration against an ephemeral PostgreSQL/Supabase-auth fixture.

The CI job supplies DATABASE_URL. This test never targets a hosted Supabase project.
"""
import os
from uuid import uuid4

import psycopg
import pytest

DATABASE_URL = os.getenv("DATABASE_URL")
pytestmark = pytest.mark.skipif(not DATABASE_URL, reason="DATABASE_URL is only set in CI")


@pytest.fixture(scope="module", autouse=True)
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
        migration = (os.path.join(os.path.dirname(__file__), "..", "migrations", "0001_initial_schema.sql"))
        with open(migration, encoding="utf-8") as sql_file:
            conn.execute(sql_file.read())

        user_a, user_b = uuid4(), uuid4()
        category = uuid4()
        conn.execute(
            "insert into auth.users (id, raw_user_meta_data) values (%s, %s), (%s, %s)",
            (user_a, '{"display_name":"Submitter A","role":"administrator"}',
             user_b, '{"display_name":"Submitter B"}'),
        )
        conn.execute(
            """insert into public.categories (id, slug, name, description)
               values (%s, 'privacy-tools', 'Privacy Tools', 'Public category')""",
            (category,),
        )
        active_id, pending_id = uuid4(), uuid4()
        conn.execute(
            """insert into public.listings
               (id, category_id, name, onion_address, description, publication_status)
               values
               (%s, %s, 'Active listing', %s, 'Public description', 'ACTIVE'),
               (%s, %s, 'Pending listing', %s, 'Not public', 'PENDING_REVIEW')""",
            (active_id, category, "a" * 56 + ".onion",
             pending_id, category, "b" * 56 + ".onion"),
        )
        conn.execute(
            """insert into public.submissions
               (submitter_id, proposed_name, proposed_onion_address,
                proposed_description, category_id)
               values (%s, 'A submission', %s, 'Private submission', %s)""",
            (user_a, "c" * 56 + ".onion", category),
        )
    return {"user_a": user_a, "user_b": user_b, "active_id": active_id}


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
                    ("d" * 56 + ".onion",),
                )
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            with conn.transaction():
                conn.execute(
                    "update public.profiles set role = 'administrator' where id = %s",
                    (migrated_database["user_a"],),
                )


def test_second_submitter_cannot_read_first_submitters_submission(migrated_database):
    with psycopg.connect(DATABASE_URL) as conn:
        conn.execute("set role authenticated")
        conn.execute("select set_config('request.jwt.claim.sub', %s, false)", (str(migrated_database["user_b"]),))
        assert conn.execute("select count(*) from public.submissions").fetchone()[0] == 0
