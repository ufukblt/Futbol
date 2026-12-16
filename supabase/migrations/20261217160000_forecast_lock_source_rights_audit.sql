create table if not exists public.forecast_lock_rights_audits (
  audit_id bigint generated always as identity primary key,
  forecast_id text not null references public.football_forecast_locks(forecast_id),
  source_name text not null,
  source_snapshot_id text not null,
  rights_status text not null check (rights_status in (
    'NON_COMMERCIAL',
    'UNVERIFIED_PUBLIC_ENDPOINT',
    'DERIVED_FROM_UNCLEARED_SOURCES',
    'PITCHAPI_INTERNAL_ONLY',
    'USER_SUPPLIED_RIGHTS_UNVERIFIED',
    'CLEARED_CC0',
    'CLEARED_ODBL',
    'CLEARED_STRIKERAPI'
  )),
  commercial_use_permitted boolean,
  decision text not null,
  evidence jsonb not null default '{}'::jsonb,
  audited_at_utc timestamptz not null,
  inserted_at timestamptz not null default now(),
  unique (forecast_id, source_snapshot_id)
);

alter table public.forecast_lock_rights_audits enable row level security;
revoke all on public.forecast_lock_rights_audits from anon, authenticated;
grant select, insert on public.forecast_lock_rights_audits to service_role;
grant usage, select on sequence public.forecast_lock_rights_audits_audit_id_seq to service_role;

create or replace function public.prevent_forecast_lock_rights_audit_mutation()
returns trigger language plpgsql set search_path = ''
as $function$
begin
  raise exception 'FORECAST_LOCK_RIGHTS_AUDIT_APPEND_ONLY';
end;
$function$;

drop trigger if exists trg_forecast_lock_rights_audits_immutable on public.forecast_lock_rights_audits;
create trigger trg_forecast_lock_rights_audits_immutable
before update or delete on public.forecast_lock_rights_audits
for each row execute function public.prevent_forecast_lock_rights_audit_mutation();

insert into public.forecast_lock_rights_audits
  (forecast_id,source_name,source_snapshot_id,rights_status,commercial_use_permitted,decision,evidence,audited_at_utc)
select
  l.forecast_id,
  split_part(s.snapshot_id,':',1) as source_name,
  s.snapshot_id,
  case
    when s.snapshot_id like 'open-matchday:%' then 'NON_COMMERCIAL'
    when s.snapshot_id like 'espn:%' then 'UNVERIFIED_PUBLIC_ENDPOINT'
    when s.snapshot_id like 'fixture_reconciliation:%' or s.snapshot_id like 'fixture_reconciliation_sha256:%' then 'DERIVED_FROM_UNCLEARED_SOURCES'
    when s.snapshot_id like 'pitchapi_%' then 'PITCHAPI_INTERNAL_ONLY'
    when s.snapshot_id like 'canonical_workbook:%' then 'USER_SUPPLIED_RIGHTS_UNVERIFIED'
    else 'UNVERIFIED_PUBLIC_ENDPOINT'
  end as rights_status,
  case
    when s.snapshot_id like 'open-matchday:%' then false
    when s.snapshot_id like 'pitchapi_%' then false
    else null
  end as commercial_use_permitted,
  case
    when s.snapshot_id like 'open-matchday:%' then 'EXCLUDE_FROM_COMMERCIAL_PHASE1_LOCK_COUNT_NONCOMMERCIAL_LICENSE'
    when s.snapshot_id like 'espn:%' then 'EXCLUDE_FROM_COMMERCIAL_PHASE1_LOCK_COUNT_RIGHTS_UNVERIFIED'
    when s.snapshot_id like 'fixture_reconciliation:%' or s.snapshot_id like 'fixture_reconciliation_sha256:%' then 'EXCLUDE_FROM_COMMERCIAL_PHASE1_LOCK_COUNT_DERIVED_FROM_UNCLEARED_SOURCES'
    when s.snapshot_id like 'pitchapi_%' then 'EXCLUDE_FROM_COMMERCIAL_PHASE1_LOCK_COUNT_INTERNAL_ONLY_PROVIDER_TERMS'
    when s.snapshot_id like 'canonical_workbook:%' then 'EXCLUDE_PENDING_CANONICAL_WORKBOOK_ROW_LEVEL_PROVENANCE'
    else 'EXCLUDE_PENDING_SOURCE_RIGHTS_REVIEW'
  end as decision,
  jsonb_build_object(
    'immutable_lock_preserved', true,
    'audit_basis', '2026-12-17 source-rights review',
    'source_snapshot_id_is_hash_identifier', true,
    'raw_source_payload_revalidated', false
  ) as evidence,
  now()
from public.football_forecast_locks l
cross join lateral jsonb_array_elements_text(l.source_snapshot_ids) as s(snapshot_id)
on conflict (forecast_id,source_snapshot_id) do nothing;
