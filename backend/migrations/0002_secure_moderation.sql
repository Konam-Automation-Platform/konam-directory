-- B3 secure moderation workflow.
-- Review-only migration. Do NOT apply to a hosted database without separate approval.
begin;

-- Moderators must not update submissions directly. All decisions go through the
-- atomic function below, which updates the submission and appends its audit row.
drop policy if exists submissions_moderator_update on public.submissions;
revoke update on public.submissions from authenticated;

create or replace function public.moderate_submission(
    p_submission_id uuid,
    p_decision public.submission_status,
    p_reason text
)
returns table (
    id uuid,
    proposed_name text,
    proposed_onion_address text,
    status public.submission_status,
    moderator_reason text,
    decided_at timestamptz
)
language plpgsql
security definer
set search_path = ''
as $$
declare
    v_actor uuid;
    v_role public.app_role;
    v_submission public.submissions%rowtype;
    v_decided_at timestamptz := now();
    v_action text;
begin
    v_actor := auth.uid();
    if v_actor is null then
        raise exception 'authentication required' using errcode = '28000';
    end if;

    select p.role into v_role
    from public.profiles as p
    where p.id = v_actor;

    if v_role is null or v_role not in ('moderator', 'administrator') then
        raise exception 'moderator role required' using errcode = '42501';
    end if;

    if p_decision is null or p_decision not in ('APPROVED', 'REJECTED') then
        raise exception 'decision must be APPROVED or REJECTED' using errcode = '22023';
    end if;

    if p_reason is null or char_length(btrim(p_reason)) < 3
       or char_length(p_reason) > 2000 then
        raise exception 'a reason of 3 to 2000 characters is required' using errcode = '22023';
    end if;

    select s.* into v_submission
    from public.submissions as s
    where s.id = p_submission_id
    for update;

    if not found then
        raise exception 'submission not found' using errcode = 'P0002';
    end if;

    if v_submission.status <> 'PENDING_REVIEW' then
        raise exception 'submission has already been decided' using errcode = '55000';
    end if;

    if p_decision = 'APPROVED' then
        insert into public.listings (
            category_id, name, onion_address, description,
            authenticity_status, availability_status, risk_status,
            publication_status, submitted_by, reviewed_by,
            submitted_at, reviewed_at
        )
        values (
            v_submission.category_id, v_submission.proposed_name,
            v_submission.proposed_onion_address, v_submission.proposed_description,
            'UNVERIFIED', 'UNKNOWN', 'NO_KNOWN_CONCERNS_REPORTED',
            'ACTIVE', v_submission.submitter_id, v_actor,
            v_submission.created_at, v_decided_at
        );
        v_action := 'SUBMISSION_APPROVED';
    else
        v_action := 'SUBMISSION_REJECTED';
    end if;

    update public.submissions
    set status = p_decision,
        moderator_id = v_actor,
        moderator_reason = btrim(p_reason),
        decided_at = v_decided_at,
        updated_at = v_decided_at
    where submissions.id = p_submission_id;

    insert into public.moderation_actions (
        actor_id, target_type, target_id, action, reason, metadata
    )
    values (
        v_actor, 'submission', p_submission_id, v_action,
        btrim(p_reason), jsonb_build_object('decision', p_decision::text)
    );

    return query
    select s.id, s.proposed_name, s.proposed_onion_address,
           s.status, s.moderator_reason, s.decided_at
    from public.submissions as s
    where s.id = p_submission_id;
end;
$$;

revoke all on function public.moderate_submission(uuid, public.submission_status, text)
    from public, anon;
grant execute on function public.moderate_submission(uuid, public.submission_status, text)
    to authenticated;

commit;
