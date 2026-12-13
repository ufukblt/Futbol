-- Append-only per-shot xG snapshots, separate from match aggregates.
create table if not exists public.pitchapi_shot_xg_snapshots (
  id bigint generated always as identity primary key,
  provider text not null default 'pitchapi' check (provider = 'pitchapi'),
  provider_match_id text not null,
  ingestion_run_id bigint not null references public.pitchapi_ingestion_runs(id),
  shot_key text not null,
  period_index integer not null check (period_index >= 0),
  period text,
  minute integer check (minute is null or minute >= 0),
  team_id text not null,
  player_id text,
  x numeric(10,6),
  y numeric(10,6),
  expected_goals numeric(10,6) not null check (expected_goals >= 0),
  situation text,
  result text,
  shot_payload_sha256 text not null check (shot_payload_sha256 ~ '^[0-9a-f]{64}$'),
  observed_at_utc timestamptz not null,
  created_at timestamptz not null default now(),
  unique (provider, provider_match_id, ingestion_run_id, shot_key)
);
create index if not exists pitchapi_shot_xg_match_idx
  on public.pitchapi_shot_xg_snapshots (provider_match_id, ingestion_run_id);
create index if not exists pitchapi_shot_xg_team_idx
  on public.pitchapi_shot_xg_snapshots (team_id, observed_at_utc desc);
alter table public.pitchapi_shot_xg_snapshots enable row level security;
revoke all on public.pitchapi_shot_xg_snapshots from anon, authenticated;
grant select, insert on public.pitchapi_shot_xg_snapshots to service_role;
grant usage, select on sequence public.pitchapi_shot_xg_snapshots_id_seq to service_role;
create or replace function public.prevent_pitchapi_shot_xg_snapshot_mutation()
returns trigger
language plpgsql
set search_path = ''
as $function$
begin
  raise exception 'PITCHAPI_SHOT_SNAPSHOT_APPEND_ONLY';
end;
$function$;
drop trigger if exists trg_pitchapi_shot_xg_snapshots_immutable on public.pitchapi_shot_xg_snapshots;
create trigger trg_pitchapi_shot_xg_snapshots_immutable
before update or delete on public.pitchapi_shot_xg_snapshots
for each row execute function public.prevent_pitchapi_shot_xg_snapshot_mutation();
