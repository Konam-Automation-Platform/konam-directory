-- Konam Directory initial PostgreSQL schema.
-- Review-only migration. Do NOT apply to a hosted database without separate approval.
-- Designed for Supabase PostgreSQL (auth.users and auth.uid()).

begin;

create extension if not exists pgcrypto;

create schema if not exists private;
revoke all on schema private from public, anon;
grant usage on schema private to authenticated;

create type public.app_role as enum ('submitter', 'moderator', 'administrator');
create type public.authenticity_status as enum ('VERIFIED', 'UNVERIFIED', 'DISPUTED');
create type public.availability_status as enum ('UNKNOWN', 'AVAILABLE', 'UNAVAILABLE', 'CHECK_FAILED');
create type public.risk_status as enum ('NO_KNOWN_CONCERNS_REPORTED', 'CAUTION', 'HIGH_RISK', 'UNDER_INVESTIGATION');
create type public.listing_publication_status as enum ('PENDING_REVIEW', 'ACTIVE', 'SUSPENDED', 'ARCHIVED', 'REJECTED');
create type public.submission_status as enum ('PENDING_REVIEW', 'APPROVED', 'REJECTED', 'WITHDRAWN');

create table public.profiles (
    id uuid primary key references auth.users(id) on delete cascade,
    display_name text check (display_name is null or char_length(display_name) <= 80),
    role public.app_role not null default 'submitter',
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

create table public.categories (
    id uuid primary key default gen_random_uuid(),
    slug text not null unique check (slug ~ '^[a-z0-9]+(-[a-z0-9]+)*$'),
    name text not null check (char_length(name) between 1 and 80),
    description text not null check (char_length(description) <= 500),
    is_active boolean not null default true,
    sort_order integer not null default 0,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

create table public.listings (
    id uuid primary key default gen_random_uuid(),
    category_id uuid not null references public.categories(id) on delete restrict,
    name text not null check (char_length(name) between 1 and 120),
    onion_address text not null unique
        check (onion_address ~* '^[a-z2-7]{56}\.onion$'),
    description text not null check (char_length(description) between 1 and 2000),
    claimed_operator text check (claimed_operator is null or char_length(claimed_operator) <= 160),
    official_reference_url text check (official_reference_url is null or char_length(official_reference_url) <= 500),
    authenticity_status public.authenticity_status not null default 'UNVERIFIED',
    availability_status public.availability_status not null default 'UNKNOWN',
    risk_status public.risk_status not null default 'NO_KNOWN_CONCERNS_REPORTED',
    publication_status public.listing_publication_status not null default 'PENDING_REVIEW',
    submitted_by uuid references public.profiles(id) on delete set null,
    reviewed_by uuid references public.profiles(id) on delete set null,
    submitted_at timestamptz not null default now(),
    reviewed_at timestamptz,
    last_checked_at timestamptz,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

create table public.submissions (
    id uuid primary key default gen_random_uuid(),
    submitter_id uuid not null references public.profiles(id) on delete restrict,
    proposed_name text not null check (char_length(proposed_name) between 1 and 120),
    proposed_onion_address text not null
        check (proposed_onion_address ~* '^[a-z2-7]{56}\.onion$'),
    proposed_description text not null check (char_length(proposed_description) between 1 and 2000),
    category_id uuid not null references public.categories(id) on delete restrict,
    evidence_reference text check (evidence_reference is null or char_length(evidence_reference) <= 500),
    status public.submission_status not null default 'PENDING_REVIEW',
    moderator_id uuid references public.profiles(id) on delete set null,
    moderator_reason text check (moderator_reason is null or char_length(moderator_reason) <= 2000),
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    decided_at timestamptz
);

create table public.moderation_actions (
    id uuid primary key default gen_random_uuid(),
    actor_id uuid not null references public.profiles(id) on delete restrict,
    target_type text not null check (target_type in ('submission', 'listing', 'report', 'category')),
    target_id uuid not null,
    action text not null check (char_length(action) between 1 and 80),
    reason text not null check (char_length(reason) between 1 and 2000),
    metadata jsonb not null default '{}'::jsonb check (pg_column_size(metadata) <= 8192),
    created_at timestamptz not null default now()
);

create index listings_public_category_idx
    on public.listings (category_id, updated_at desc)
    where publication_status = 'ACTIVE';
create index submissions_status_created_idx
    on public.submissions (status, created_at);
create index moderation_actions_target_idx
    on public.moderation_actions (target_type, target_id, created_at desc);

-- A newly registered Supabase Auth user always receives the least-privileged role.
create or replace function private.create_profile_for_auth_user()
returns trigger
language plpgsql
security definer
set search_path = ''
as $$
begin
    insert into public.profiles (id, display_name, role)
    values (new.id, nullif(new.raw_user_meta_data ->> 'display_name', ''), 'submitter')
    on conflict (id) do nothing;
    return new;
end;
$$;

revoke all on function private.create_profile_for_auth_user() from public, anon, authenticated;

drop trigger if exists on_auth_user_created_profile on auth.users;
create trigger on_auth_user_created_profile
after insert on auth.users
for each row execute function private.create_profile_for_auth_user();

-- Role lookup is performed inside PostgreSQL; client-supplied role metadata is never trusted.
create or replace function private.current_app_role()
returns public.app_role
language sql
stable
security definer
set search_path = ''
as $$
    select p.role
    from public.profiles as p
    where p.id = (select auth.uid())
    limit 1
$$;

revoke all on function private.current_app_role() from public, anon;
grant execute on function private.current_app_role() to authenticated;

alter table public.profiles enable row level security;
alter table public.categories enable row level security;
alter table public.listings enable row level security;
alter table public.submissions enable row level security;
alter table public.moderation_actions enable row level security;

-- No client insert/update policy exists for profiles; role changes require trusted admin operations.
create policy profiles_read_self_or_admin
on public.profiles for select to authenticated
using (
    id = (select auth.uid())
    or (select private.current_app_role()) = 'administrator'
);

create policy categories_read_active
on public.categories for select to anon, authenticated
using (is_active = true);

create policy categories_admin_manage
on public.categories for all to authenticated
using ((select private.current_app_role()) = 'administrator')
with check ((select private.current_app_role()) = 'administrator');

create policy listings_read_active
on public.listings for select to anon, authenticated
using (publication_status = 'ACTIVE');

-- There are intentionally no direct client insert/update/delete policies for listings.

create policy submissions_insert_self
on public.submissions for insert to authenticated
with check (
    submitter_id = (select auth.uid())
    and status = 'PENDING_REVIEW'
    and moderator_id is null
    and moderator_reason is null
    and decided_at is null
);

create policy submissions_read_own_or_moderator
on public.submissions for select to authenticated
using (
    submitter_id = (select auth.uid())
    or (select private.current_app_role()) in ('moderator', 'administrator')
);

create policy submissions_moderator_update
on public.submissions for update to authenticated
using ((select private.current_app_role()) in ('moderator', 'administrator'))
with check ((select private.current_app_role()) in ('moderator', 'administrator'));

create policy moderation_actions_read_admin
on public.moderation_actions for select to authenticated
using ((select private.current_app_role()) = 'administrator');

-- Audit rows are append-only through trusted server operations; no client write policies.

-- Remove any platform/default table grants before adding the minimum required privileges.
-- This is scoped to these new tables only; it does not alter unrelated public-schema objects.
revoke all on table public.profiles from anon, authenticated;
revoke all on table public.categories from anon, authenticated;
revoke all on table public.listings from anon, authenticated;
revoke all on table public.submissions from anon, authenticated;
revoke all on table public.moderation_actions from anon, authenticated;

grant select (id, display_name, role, created_at, updated_at)
    on public.profiles to authenticated;
grant insert, update, delete on public.categories to authenticated;
grant select on public.submissions to authenticated;
grant insert (
    submitter_id, proposed_name, proposed_onion_address,
    proposed_description, category_id, evidence_reference
) on public.submissions to authenticated;
grant update (status, moderator_id, moderator_reason, decided_at, updated_at)
    on public.submissions to authenticated;
grant select on public.moderation_actions to authenticated;

-- Column grants plus security-invoker views ensure the public contract cannot expose private fields.
grant select (id, slug, name, description, sort_order, is_active)
    on public.categories to anon, authenticated;
grant select (
    id, category_id, name, onion_address, description,
    authenticity_status, availability_status, risk_status,
    reviewed_at, last_checked_at, updated_at, publication_status
) on public.listings to anon, authenticated;

create or replace view public.public_categories
with (security_invoker = true)
as
select id, slug, name, description, sort_order
from public.categories
where is_active = true;

create or replace view public.public_listings
with (security_invoker = true)
as
select
    l.id,
    l.name,
    l.onion_address,
    l.description,
    c.slug as category,
    l.authenticity_status,
    l.availability_status,
    l.risk_status,
    l.reviewed_at,
    l.last_checked_at,
    l.updated_at
from public.listings as l
join public.categories as c on c.id = l.category_id
where l.publication_status = 'ACTIVE'
  and c.is_active = true;

grant select on public.public_categories, public.public_listings to anon, authenticated;

commit;
