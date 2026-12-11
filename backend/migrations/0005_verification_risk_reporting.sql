-- B5: evidence-based verification, independent availability observations, and private risk reports.
-- Review-only migration. Do NOT apply to a hosted database without separate approval.
begin;

create type public.risk_report_status as enum ('NEW', 'TRIAGED', 'ESCALATED', 'RESOLVED', 'DISMISSED');
create type public.risk_report_severity as enum ('LOW', 'MEDIUM', 'HIGH', 'CRITICAL');

create table public.verification_records (
    id uuid primary key default gen_random_uuid(),
    listing_id uuid not null references public.listings(id) on delete restrict,
    reviewer_id uuid not null references public.profiles(id) on delete restrict,
    outcome public.authenticity_status not null,
    evidence_summary text not null check (char_length(btrim(evidence_summary)) between 10 and 4000),
    evidence_reference text check (evidence_reference is null or char_length(evidence_reference) <= 1000),
    reviewed_at timestamptz not null default now(),
    next_review_at timestamptz,
    created_at timestamptz not null default now(),
    check (next_review_at is null or next_review_at >= reviewed_at)
);
create index verification_records_listing_reviewed_idx
    on public.verification_records (listing_id, reviewed_at desc);

create table public.availability_checks (
    id uuid primary key default gen_random_uuid(),
    listing_id uuid not null references public.listings(id) on delete restrict,
    checked_by uuid not null references public.profiles(id) on delete restrict,
    outcome public.availability_status not null,
    observation text check (observation is null or char_length(observation) <= 1000),
    checked_at timestamptz not null default now(),
    created_at timestamptz not null default now()
);
create index availability_checks_listing_checked_idx
    on public.availability_checks (listing_id, checked_at desc);

create table public.risk_reports (
    id uuid primary key default gen_random_uuid(),
    listing_id uuid not null references public.listings(id) on delete restrict,
    reporter_id uuid not null references public.profiles(id) on delete restrict,
    reason_code text not null check (reason_code ~ '^[a-z][a-z0-9_-]{1,39}$'),
    description text not null check (char_length(btrim(description)) between 20 and 4000),
    status public.risk_report_status not null default 'NEW',
    severity public.risk_report_severity not null default 'MEDIUM',
    assigned_to uuid references public.profiles(id) on delete set null,
    internal_note text check (internal_note is null or char_length(internal_note) <= 4000),
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    resolved_at timestamptz
);
create index risk_reports_queue_idx
    on public.risk_reports (status, severity, created_at);
create index risk_reports_listing_idx
    on public.risk_reports (listing_id, created_at desc);

alter table public.verification_records enable row level security;
alter table public.availability_checks enable row level security;
alter table public.risk_reports enable row level security;

-- These records contain reviewer notes, evidence references, reporter identities,
-- and allegations. They are private to moderators/administrators.
create policy verification_records_moderator_read
on public.verification_records for select to authenticated
using ((select private.current_app_role()) in ('moderator', 'administrator'));
create policy availability_checks_moderator_read
on public.availability_checks for select to authenticated
using ((select private.current_app_role()) in ('moderator', 'administrator'));
create policy risk_reports_moderator_read
on public.risk_reports for select to authenticated
using ((select private.current_app_role()) in ('moderator', 'administrator'));

revoke all on table public.verification_records from anon, authenticated;
revoke all on table public.availability_checks from anon, authenticated;
revoke all on table public.risk_reports from anon, authenticated;
grant select on public.verification_records, public.availability_checks, public.risk_reports to authenticated;

create or replace function public.record_listing_verification(
    p_listing_id uuid,
    p_outcome public.authenticity_status,
    p_evidence_summary text,
    p_evidence_reference text default null,
    p_next_review_at timestamptz default null
)
returns table (
    id uuid,
    listing_id uuid,
    outcome public.authenticity_status,
    reviewer_id uuid,
    reviewed_at timestamptz,
    next_review_at timestamptz
)
language plpgsql
security definer
set search_path = ''
as $$
declare
    v_actor uuid := auth.uid();
    v_role public.app_role;
    v_record public.verification_records%rowtype;
begin
    if v_actor is null then
        raise exception 'authentication required' using errcode = '28000';
    end if;
    select p.role into v_role from public.profiles p where p.id = v_actor;
    if v_role is null or v_role not in ('moderator', 'administrator') then
        raise exception 'moderator role required' using errcode = '42501';
    end if;
    if p_outcome is null or p_evidence_summary is null
       or char_length(btrim(p_evidence_summary)) not between 10 and 4000
       or (p_evidence_reference is not null and char_length(p_evidence_reference) > 1000)
       or (p_next_review_at is not null and p_next_review_at < now()) then
        raise exception 'valid outcome, evidence summary, and review date are required' using errcode = '22023';
    end if;
    perform 1 from public.listings l where l.id = p_listing_id and l.publication_status = 'ACTIVE' for update;
    if not found then
        raise exception 'active listing not found' using errcode = 'P0002';
    end if;
    insert into public.verification_records
        (listing_id, reviewer_id, outcome, evidence_summary, evidence_reference, next_review_at)
    values
        (p_listing_id, v_actor, p_outcome, btrim(p_evidence_summary), nullif(btrim(p_evidence_reference), ''), p_next_review_at)
    returning * into v_record;
    update public.listings
       set authenticity_status = p_outcome,
           reviewed_by = v_actor,
           reviewed_at = v_record.reviewed_at,
           updated_at = v_record.reviewed_at
     where listings.id = p_listing_id;
    insert into public.moderation_actions
        (actor_id, target_type, target_id, action, reason, metadata)
    values
        (v_actor, 'listing', p_listing_id, 'AUTHENTICITY_' || p_outcome::text,
         'Evidence-based authenticity review recorded',
         jsonb_build_object('verification_record_id', v_record.id, 'outcome', p_outcome::text));
    return query select v_record.id, v_record.listing_id, v_record.outcome,
                        v_record.reviewer_id, v_record.reviewed_at, v_record.next_review_at;
end;
$$;

create or replace function public.record_availability_check(
    p_listing_id uuid,
    p_outcome public.availability_status,
    p_observation text default null
)
returns table (id uuid, listing_id uuid, outcome public.availability_status, checked_at timestamptz)
language plpgsql
security definer
set search_path = ''
as $$
declare
    v_actor uuid := auth.uid();
    v_role public.app_role;
    v_check public.availability_checks%rowtype;
begin
    if v_actor is null then
        raise exception 'authentication required' using errcode = '28000';
    end if;
    select p.role into v_role from public.profiles p where p.id = v_actor;
    if v_role is null or v_role not in ('moderator', 'administrator') then
        raise exception 'moderator role required' using errcode = '42501';
    end if;
    if p_outcome is null or (p_observation is not null and char_length(p_observation) > 1000) then
        raise exception 'valid availability outcome required' using errcode = '22023';
    end if;
    perform 1 from public.listings l where l.id = p_listing_id and l.publication_status = 'ACTIVE' for update;
    if not found then
        raise exception 'active listing not found' using errcode = 'P0002';
    end if;
    insert into public.availability_checks (listing_id, checked_by, outcome, observation)
    values (p_listing_id, v_actor, p_outcome, nullif(btrim(p_observation), ''))
    returning * into v_check;
    update public.listings
       set availability_status = p_outcome,
           last_checked_at = v_check.checked_at,
           updated_at = v_check.checked_at
     where listings.id = p_listing_id;
    insert into public.moderation_actions
        (actor_id, target_type, target_id, action, reason, metadata)
    values
        (v_actor, 'listing', p_listing_id, 'AVAILABILITY_' || p_outcome::text,
         'Availability observation recorded separately from authenticity',
         jsonb_build_object('availability_check_id', v_check.id, 'outcome', p_outcome::text));
    return query select v_check.id, v_check.listing_id, v_check.outcome, v_check.checked_at;
end;
$$;

create or replace function public.submit_risk_report(
    p_listing_id uuid,
    p_reason_code text,
    p_description text
)
returns table (id uuid, status public.risk_report_status, created_at timestamptz)
language plpgsql
security definer
set search_path = ''
as $$
declare
    v_actor uuid := auth.uid();
    v_report public.risk_reports%rowtype;
    v_recent_count integer;
begin
    if v_actor is null then
        raise exception 'authentication required' using errcode = '28000';
    end if;
    if p_reason_code is null or p_reason_code !~ '^[a-z][a-z0-9_-]{1,39}$'
       or p_description is null or char_length(btrim(p_description)) not between 20 and 4000 then
        raise exception 'valid report reason and description are required' using errcode = '22023';
    end if;
    perform pg_catalog.pg_advisory_xact_lock(pg_catalog.hashtextextended(v_actor::text, 0));
    select count(*) into v_recent_count
      from public.risk_reports r
     where r.reporter_id = v_actor
       and r.created_at >= now() - interval '1 hour';
    if v_recent_count >= 5 then
        raise exception 'risk report rate limit exceeded' using errcode = 'PT429';
    end if;
    if not exists (
        select 1 from public.listings l
         where l.id = p_listing_id and l.publication_status = 'ACTIVE'
    ) then
        raise exception 'active listing not found' using errcode = 'P0002';
    end if;
    insert into public.risk_reports (listing_id, reporter_id, reason_code, description)
    values (p_listing_id, v_actor, p_reason_code, btrim(p_description))
    returning * into v_report;
    return query select v_report.id, v_report.status, v_report.created_at;
end;
$$;

create or replace function public.triage_risk_report(
    p_report_id uuid,
    p_status public.risk_report_status,
    p_severity public.risk_report_severity,
    p_listing_risk_status public.risk_status,
    p_internal_note text default null
)
returns table (id uuid, status public.risk_report_status, severity public.risk_report_severity, updated_at timestamptz)
language plpgsql
security definer
set search_path = ''
as $$
declare
    v_actor uuid := auth.uid();
    v_role public.app_role;
    v_report public.risk_reports%rowtype;
    v_now timestamptz := now();
begin
    if v_actor is null then
        raise exception 'authentication required' using errcode = '28000';
    end if;
    select p.role into v_role from public.profiles p where p.id = v_actor;
    if v_role is null or v_role not in ('moderator', 'administrator') then
        raise exception 'moderator role required' using errcode = '42501';
    end if;
    if p_status is null or p_severity is null or p_listing_risk_status is null
       or (p_internal_note is not null and char_length(p_internal_note) > 4000) then
        raise exception 'valid triage decision required' using errcode = '22023';
    end if;
    select r.* into v_report from public.risk_reports r where r.id = p_report_id for update;
    if not found then
        raise exception 'risk report not found' using errcode = 'P0002';
    end if;
    if v_report.status in ('RESOLVED', 'DISMISSED') then
        raise exception 'closed report cannot be changed' using errcode = '55000';
    end if;
    update public.risk_reports
       set status = p_status,
           severity = p_severity,
           assigned_to = case when p_status in ('TRIAGED', 'ESCALATED') then v_actor else assigned_to end,
           internal_note = coalesce(nullif(btrim(p_internal_note), ''), internal_note),
           resolved_at = case when p_status in ('RESOLVED', 'DISMISSED') then v_now else null end,
           updated_at = v_now
     where risk_reports.id = p_report_id;
    update public.listings
       set risk_status = p_listing_risk_status,
           updated_at = v_now
     where listings.id = v_report.listing_id;
    insert into public.moderation_actions
        (actor_id, target_type, target_id, action, reason, metadata)
    values
        (v_actor, 'report', p_report_id, 'RISK_REPORT_' || p_status::text,
         'Private risk report triage decision',
         jsonb_build_object('severity', p_severity::text, 'listing_risk_status', p_listing_risk_status::text));
    return query select r.id, r.status, r.severity, r.updated_at
      from public.risk_reports r where r.id = p_report_id;
end;
$$;

revoke all on function public.record_listing_verification(uuid, public.authenticity_status, text, text, timestamptz) from public, anon;
revoke all on function public.record_availability_check(uuid, public.availability_status, text) from public, anon;
revoke all on function public.submit_risk_report(uuid, text, text) from public, anon;
revoke all on function public.triage_risk_report(uuid, public.risk_report_status, public.risk_report_severity, public.risk_status, text) from public, anon;
grant execute on function public.record_listing_verification(uuid, public.authenticity_status, text, text, timestamptz) to authenticated;
grant execute on function public.record_availability_check(uuid, public.availability_status, text) to authenticated;
grant execute on function public.submit_risk_report(uuid, text, text) to authenticated;
grant execute on function public.triage_risk_report(uuid, public.risk_report_status, public.risk_report_severity, public.risk_status, text) to authenticated;

commit;

       or p_description is null or char_length(btrim(p_description)) not between 20 and 4000 then
        raise exception 'valid report reason and description are required' using errcode = '22023';
    end if;
    perform pg_catalog.pg_advisory_xact_lock(pg_catalog.hashtextextended(v_actor::text, 0));
    select count(*) into v_recent_count from public.risk_reports r
     where r.reporter_id = v_actor and r.created_at >= now() - interval '1 hour';
    if v_recent_count >= 5 then
        raise exception 'risk report rate limit exceeded' using errcode = 'PT429';
    end if;
    if not exists (select 1 from public.listings l where l.id = p_listing_id and l.publication_status = 'ACTIVE') then
        raise exception 'active listing not found' using errcode = 'P0002';
    end if;
    insert into public.risk_reports (listing_id, reporter_id, reason_code, description)
    values (p_listing_id, v_actor, p_reason_code, btrim(p_description))
    returning * into v_report;
    return query select v_report.id, v_report.status, v_report.created_at;
end;
$$;

create or replace function public.triage_risk_report(
    p_report_id uuid,
    p_status public.risk_report_status,
    p_severity public.risk_report_severity,
    p_listing_risk_status public.risk_status,
    p_internal_note text default null
)
returns table (id uuid, status public.risk_report_status, severity public.risk_report_severity, updated_at timestamptz)
language plpgsql
security definer
set search_path = ''
as $$
declare
    v_actor uuid := auth.uid();
    v_role public.app_role;
    v_report public.risk_reports%rowtype;
    v_now timestamptz := now();
begin
    if v_actor is null then
        raise exception 'authentication required' using errcode = '28000';
    end if;
    select p.role into v_role from public.profiles p where p.id = v_actor;
    if v_role is null or v_role not in ('moderator', 'administrator') then
        raise exception 'moderator role required' using errcode = '42501';
    end if;
    if p_status is null or p_severity is null or p_listing_risk_status is null
       or (p_internal_note is not null and char_length(p_internal_note) > 4000) then
        raise exception 'valid triage decision required' using errcode = '22023';
    end if;
    select r.* into v_report from public.risk_reports r where r.id = p_report_id for update;
    if not found then
        raise exception 'risk report not found' using errcode = 'P0002';
    end if;
    if v_report.status in ('RESOLVED', 'DISMISSED') then
        raise exception 'closed report cannot be changed' using errcode = '55000';
    end if;
    update public.risk_reports
       set status = p_status,
           severity = p_severity,
           assigned_to = case when p_status in ('TRIAGED', 'ESCALATED') then v_actor else assigned_to end,
           internal_note = coalesce(nullif(btrim(p_internal_note), ''), internal_note),
           resolved_at = case when p_status in ('RESOLVED', 'DISMISSED') then v_now else null end,
           updated_at = v_now
     where risk_reports.id = p_report_id;
    update public.listings
       set risk_status = p_listing_risk_status,
           updated_at = v_now
     where listings.id = v_report.listing_id;
    insert into public.moderation_actions
        (actor_id, target_type, target_id, action, reason, metadata)
    values
        (v_actor, 'report', p_report_id, 'RISK_REPORT_' || p_status::text,
         'Private risk report triage decision',
         jsonb_build_object('severity', p_severity::text, 'listing_risk_status', p_listing_risk_status::text));
    return query select r.id, r.status, r.severity, r.updated_at
      from public.risk_reports r where r.id = p_report_id;
end;
$$;

revoke all on function public.record_listing_verification(uuid, public.authenticity_status, text, text, timestamptz) from public, anon;
revoke all on function public.record_availability_check(uuid, public.availability_status, text) from public, anon;
revoke all on function public.submit_risk_report(uuid, text, text) from public, anon;
revoke all on function public.triage_risk_report(uuid, public.risk_report_status, public.risk_report_severity, public.risk_status, text) from public, anon;
grant execute on function public.record_listing_verification(uuid, public.authenticity_status, text, text, timestamptz) to authenticated;
grant execute on function public.record_availability_check(uuid, public.availability_status, text) to authenticated;
grant execute on function public.submit_risk_report(uuid, text, text) to authenticated;
grant execute on function public.triage_risk_report(uuid, public.risk_report_status, public.risk_report_severity, public.risk_status, text) to authenticated;

commit;
