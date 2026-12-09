-- B4 submission abuse controls.
-- Review artifact only. Do not apply to hosted databases without separate approval.
begin;

-- A pending submission for an address must be unique. Active listings are
-- checked by the submission function as well; the moderation transaction and
-- this index preserve atomicity for concurrent pending submissions.
create unique index submissions_pending_onion_address_uidx
    on public.submissions (lower(proposed_onion_address))
    where status = 'PENDING_REVIEW';

create or replace function public.submit_directory_resource(
    p_name text,
    p_onion_address text,
    p_description text,
    p_category_id uuid,
    p_evidence_reference text default null
)
returns table (
    id uuid,
    proposed_name text,
    proposed_onion_address text,
    proposed_description text,
    category_id uuid,
    status public.submission_status,
    created_at timestamptz
)
language plpgsql
security definer
set search_path = ''
as $$
declare
    v_user uuid;
    v_created_count integer;
begin
    v_user := auth.uid();
    if v_user is null then
        raise exception 'authentication required' using errcode = '28000';
    end if;

    if p_name is null or char_length(btrim(p_name)) not between 1 and 120
       or p_onion_address is null
       or p_onion_address !~* '^[a-z2-7]{56}\.onion$'
       or p_description is null or char_length(btrim(p_description)) not between 1 and 2000
       or p_category_id is null
       or (p_evidence_reference is not null and char_length(p_evidence_reference) > 500) then
        raise exception 'invalid submission fields' using errcode = '22023';
    end if;

    -- Serialize requests per account so concurrent submissions cannot bypass
    -- the hourly quota.
    perform pg_advisory_xact_lock(hashtextextended(v_user::text, 0));

    select count(*) into v_created_count
    from public.submissions as s
    where s.submitter_id = v_user
      and s.created_at >= now() - interval '1 hour';

    if v_created_count >= 5 then
        raise exception 'submission rate limit reached' using errcode = 'PT429';
    end if;

    if exists (
        select 1 from public.listings as l
        where lower(l.onion_address) = lower(p_onion_address)
          and l.publication_status = 'ACTIVE'
    ) or exists (
        select 1 from public.submissions as s
        where lower(s.proposed_onion_address) = lower(p_onion_address)
          and s.status = 'PENDING_REVIEW'
    ) then
        raise exception 'onion address already listed or awaiting review' using errcode = '23505';
    end if;

    return query
    insert into public.submissions (
        submitter_id, proposed_name, proposed_onion_address,
        proposed_description, category_id, evidence_reference
    )
    values (
        v_user, btrim(p_name), lower(p_onion_address),
        btrim(p_description), p_category_id, p_evidence_reference
    )
    returning submissions.id, submissions.proposed_name,
        submissions.proposed_onion_address, submissions.proposed_description,
        submissions.category_id, submissions.status, submissions.created_at;
end;
$$;

-- Submission creation now goes through the quota/duplicate-aware function.
revoke insert on public.submissions from authenticated;
revoke insert (submitter_id, proposed_name, proposed_onion_address, proposed_description, category_id, evidence_reference)
    on public.submissions from authenticated;
revoke all on function public.submit_directory_resource(text, text, text, uuid, text)
    from public, anon;
grant execute on function public.submit_directory_resource(text, text, text, uuid, text)
    to authenticated;

commit;
