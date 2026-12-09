-- B4: enforce the complete Tor v3 address checksum at the database boundary.
-- Review-only migration. Do NOT apply to a hosted database without separate approval.
begin;

-- Decode RFC 4648 Base32 and verify the Tor v3 version and SHA3-256 checksum.
-- The 56-character Base32 payload is exactly 35 bytes: 32-byte public key,
-- 2-byte checksum, and 1-byte version.
create or replace function private.is_valid_tor_v3_onion_address(p_address text)
returns boolean
language plpgsql
immutable
strict
security definer
set search_path = ''
as $$
declare
    v_alphabet constant text := 'abcdefghijklmnopqrstuvwxyz234567';
    v_bits text := '';
    v_value integer;
    v_decoded bytea := decode('', 'hex');
    v_expected bytea;
    v_index integer;
begin
    if p_address !~* '^[a-z2-7]{56}\.onion$' then
        return false;
    end if;

    for v_index in 1..56 loop
        v_value := strpos(v_alphabet, lower(substr(p_address, v_index, 1))) - 1;
        if v_value < 0 then
            return false;
        end if;
        v_bits := v_bits || lpad((v_value::bit(5))::text, 5, '0');
    end loop;

    if char_length(v_bits) <> 280 then
        return false;
    end if;

    for v_index in 0..34 loop
        v_value := substring(v_bits from (v_index * 8) + 1 for 8)::bit(8)::integer;
        v_decoded := v_decoded || decode(lpad(to_hex(v_value), 2, '0'), 'hex');
    end loop;

    if get_byte(v_decoded, 34) <> 3 then
        return false;
    end if;

    v_expected := substring(
        public.digest(
            convert_to('.onion checksum', 'UTF8')
            || substring(v_decoded from 1 for 32)
            || decode('03', 'hex'),
            'sha3-256'
        )
        from 1 for 2
    );

    return substring(v_decoded from 33 for 2) = v_expected;
end;
$$;

revoke all on function private.is_valid_tor_v3_onion_address(text)
    from public, anon, authenticated;

-- Replace the submission RPC so direct authenticated RPC callers receive
-- exactly the same checksum validation as callers passing through FastAPI.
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
       or not private.is_valid_tor_v3_onion_address(p_onion_address)
       or p_description is null or char_length(btrim(p_description)) not between 1 and 2000
       or p_category_id is null
       or (p_evidence_reference is not null and char_length(p_evidence_reference) > 500) then
        raise exception 'invalid submission fields' using errcode = '22023';
    end if;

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

revoke all on function public.submit_directory_resource(text, text, text, uuid, text)
    from public, anon;
grant execute on function public.submit_directory_resource(text, text, text, uuid, text)
    to authenticated;

commit;
 then
        return false;
    end if;

    for v_index in 1..56 loop
        v_value := strpos(v_alphabet, lower(substr(p_address, v_index, 1))) - 1;
        if v_value < 0 then
            return false;
        end if;
        v_bits := v_bits || lpad((v_value::bit(5))::text, 5, '0');
    end loop;

    if char_length(v_bits) <> 280 then
        return false;
    end if;

    for v_index in 0..34 loop
        v_value := substring(v_bits from (v_index * 8) + 1 for 8)::bit(8)::integer;
        v_decoded := v_decoded || decode(lpad(to_hex(v_value), 2, '0'), 'hex');
    end loop;

    if get_byte(v_decoded, 34) <> 3 then
        return false;
    end if;

    v_expected := substring(
        public.digest(
            convert_to('.onion checksum', 'UTF8')
            || substring(v_decoded from 1 for 32)
            || decode('03', 'hex'),
            'sha3-256'
        )
        from 1 for 2
    );

    return substring(v_decoded from 33 for 2) = v_expected;
end;
$$;

revoke all on function private.is_valid_tor_v3_onion_address(text)
    from public, anon, authenticated;

-- Replace the submission RPC so direct authenticated RPC callers receive
-- exactly the same checksum validation as callers passing through FastAPI.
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
       or not private.is_valid_tor_v3_onion_address(p_onion_address)
       or p_description is null or char_length(btrim(p_description)) not between 1 and 2000
       or p_category_id is null
       or (p_evidence_reference is not null and char_length(p_evidence_reference) > 500) then
        raise exception 'invalid submission fields' using errcode = '22023';
    end if;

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

revoke all on function public.submit_directory_resource(text, text, text, uuid, text)
    from public, anon;
grant execute on function public.submit_directory_resource(text, text, text, uuid, text)
    to authenticated;

commit;
