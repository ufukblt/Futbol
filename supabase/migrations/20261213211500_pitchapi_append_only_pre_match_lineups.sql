-- Append-only pre-match predicted/confirmed lineups from PitchAPI.
create table if not exists public.pitchapi_lineup_snapshots (
  id bigint generated always as identity primary key,
  provider text not null default 'pitchapi' check (provider = 'pitchapi'),
  provider_match_id text not null,
  league_id text not null,
  league text not null check (league in ('Premier League','La Liga','Bundesliga','Serie A','Ligue 1')),
  kickoff_utc timestamptz not null,
  observed_at_utc timestamptz not null,
  home_team_id text not null,
  home_team text not null,
  away_team_id text not null,
  away_team text not null,
  lineup_status text not null check (lineup_status in ('PREDICTED_BOTH','CONFIRMED_BOTH','MIXED')),
  home_confirmed boolean not null,
  away_confirmed boolean not null,
  home_formation text,
  away_formation text,
  home_lineup_type text,
  away_lineup_type text,
  home_coach text,
  away_coach text,
  home_starters jsonb not null check (jsonb_typeof(home_starters)='array' and jsonb_array_length(home_starters)=11),
  away_starters jsonb not null check (jsonb_typeof(away_starters)='array' and jsonb_array_length(away_starters)=11),
  home_bench jsonb not null default '[]'::jsonb check (jsonb_typeof(home_bench)='array'),
  away_bench jsonb not null default '[]'::jsonb check (jsonb_typeof(away_bench)='array'),
  lineup_payload_sha256 text not null check (lineup_payload_sha256 ~ '^[0-9a-f]{64}$'),
  match_payload_sha256 text not null check (match_payload_sha256 ~ '^[0-9a-f]{64}$'),
  source_url text not null,
  ingestion_run_id bigint not null references public.pitchapi_ingestion_runs(id),
  created_at timestamptz not null default now(),
  check (kickoff_utc > observed_at_utc),
  check (home_team_id <> away_team_id),
  unique (provider,provider_match_id,observed_at_utc,lineup_payload_sha256)
);
create index if not exists pitchapi_lineup_match_latest_idx
  on public.pitchapi_lineup_snapshots (provider_match_id,observed_at_utc desc);
create index if not exists pitchapi_lineup_league_kickoff_idx
  on public.pitchapi_lineup_snapshots (league,kickoff_utc);
alter table public.pitchapi_lineup_snapshots enable row level security;
revoke all on public.pitchapi_lineup_snapshots from anon, authenticated;
grant select,insert on public.pitchapi_lineup_snapshots to service_role;
grant usage,select on sequence public.pitchapi_lineup_snapshots_id_seq to service_role;
create or replace function public.prevent_pitchapi_lineup_snapshot_mutation()
returns trigger language plpgsql set search_path = ''
as $function$
begin
  raise exception 'PITCHAPI_LINEUP_SNAPSHOT_APPEND_ONLY';
end;
$function$;
drop trigger if exists trg_pitchapi_lineup_snapshots_immutable on public.pitchapi_lineup_snapshots;
create trigger trg_pitchapi_lineup_snapshots_immutable
before update or delete on public.pitchapi_lineup_snapshots
for each row execute function public.prevent_pitchapi_lineup_snapshot_mutation();
