create or replace function public.audit_new_forecast_lock_source_rights()
returns trigger
language plpgsql
set search_path = ''
as $function$
declare
  sid text;
  src text;
  rights text;
  commercial boolean;
  decision_text text;
  license_text text;
begin
  for sid in select jsonb_array_elements_text(new.source_snapshot_ids)
  loop
    src := split_part(sid, ':', 1);
    if sid like 'strikerapi_list_games:%' then
      rights := 'CLEARED_STRIKERAPI';
      commercial := true;
      decision_text := 'INCLUDE_IN_RIGHTS_CLEARED_PHASE1_LOCK_COUNT';
      license_text := 'StrikerAPI provider terms: own-model training and derived commercial outputs; raw payloads private and not redistributed';
    elsif sid like 'openfootball_results:%' then
      rights := 'CLEARED_CC0';
      commercial := true;
      decision_text := 'INCLUDE_IN_RIGHTS_CLEARED_PHASE1_LOCK_COUNT';
      license_text := 'CC0-1.0';
    else
      rights := 'UNVERIFIED_PUBLIC_ENDPOINT';
      commercial := null;
      decision_text := 'EXCLUDE_PENDING_SOURCE_RIGHTS_REVIEW';
      license_text := 'UNVERIFIED';
    end if;

    insert into public.forecast_lock_rights_audits
      (forecast_id, source_name, source_snapshot_id, rights_status,
       commercial_use_permitted, decision, evidence, audited_at_utc)
    values
      (new.forecast_id, src, sid, rights, commercial, decision_text,
       jsonb_build_object(
         'source_snapshot_verified_by_lock_ingest', true,
         'source_payload_hash_recomputed_by_lock_ingest', true,
         'license', license_text,
         'immutable_lock_preserved', true
       ), now())
    on conflict (forecast_id, source_snapshot_id) do nothing;
  end loop;
  return new;
end;
$function$;

drop trigger if exists trg_audit_new_forecast_lock_source_rights on public.football_forecast_locks;
create trigger trg_audit_new_forecast_lock_source_rights
after insert on public.football_forecast_locks
for each row execute function public.audit_new_forecast_lock_source_rights();