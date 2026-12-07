from pathlib import Path


MIGRATION = Path(__file__).parents[1] / "migrations" / "0001_initial_schema.sql"


def migration_sql() -> str:
    return MIGRATION.read_text(encoding="utf-8").lower()


def test_migration_enables_rls_on_every_application_table():
    sql = migration_sql()
    for table in ("profiles", "categories", "listings", "submissions", "moderation_actions"):
        assert f"alter table public.{table} enable row level security" in sql


def test_public_listing_projection_is_allowlisted_and_security_invoker():
    sql = migration_sql()
    assert "with (security_invoker = true)" in sql
    assert "create or replace view public.public_listings" in sql
    assert "where l.publication_status = 'active'" in sql
    assert "and c.is_active = true" in sql
    assert "grant select (" in sql
    assert "submitter_id" not in sql.split("create or replace view public.public_listings", 1)[1].split("grant select on public.public_categories", 1)[0]


def test_clients_cannot_write_listings_or_change_profile_roles():
    sql = migration_sql()
    assert "revoke all on table public.listings from anon, authenticated" in sql
    assert "revoke all on table public.profiles from anon, authenticated" in sql
    assert "there are intentionally no direct client insert/update/delete policies for listings" in sql
    assert "create policy profiles_read_self_or_admin" in sql
    assert "create policy submissions_insert_self" in sql


def test_signup_role_is_least_privilege_and_role_lookup_is_server_side():
    sql = migration_sql()
    assert "values (new.id, nullif(new.raw_user_meta_data ->> 'display_name', ''), 'submitter')" in sql
    assert "security definer" in sql
    assert "private.current_app_role()" in sql
    assert "grant execute on function private.current_app_role() to authenticated" in sql


def test_migration_does_not_define_network_fetch_or_proxy_behavior():
    sql = migration_sql()
    assert "http_get(" not in sql
    assert "http_post(" not in sql
    assert "create extension" in sql
