-- PitchAPI xG store. Values are private model data; service_role only.
create table if not exists public.pitchapi_ingestion_runs (
  id bigint generated always as identity primary key,
  source text not null check (source = 'pitchapi'),
  started_at timestamptz not null default now(),
  completed_at timestamptz,
  status text not null default 'started' check (status in ('started','completed','failed')),
  match_rows integer not null default 0 check (match_rows >= 0),
  team_strength_rows integer not null default 0 check (team_strength_rows >= 0),
  rejected_rows integer not null default 0 check (rejected_rows >= 0),
  metadata jsonb not null default '{}'::jsonb
);

create table if not exists public.pitchapi_match_xg (
  id bigint generated always as identity primary key,
  provider text not null default 'pitchapi' check (provider = 'pitchapi'),
  provider_match_id text not null,
  league_id text,
  league text not null,
  match_date date,
  kickoff_utc timestamptz,
  match_status text not null,
  home_team_id text not null,
  home_team text not null,
  away_team_id text not null,
  away_team text not null,
  home_xg numeric(10,6) not null check (home_xg >= 0),
  away_xg numeric(10,6) not null check (away_xg >= 0),
  home_shots integer not null check (home_shots >= 0),
  away_shots integer not null check (away_shots >= 0),
  shots_total integer not null check (shots_total > 0),
  observed_at_utc timestamptz not null,
  shot_payload_sha256 text not null check (shot_payload_sha256 ~ '^[0-9a-f]{64}$'),
  match_payload_sha256 text not null check (match_payload_sha256 ~ '^[0-9a-f]{64}$'),
  xg_complete boolean not null check (xg_complete is true),
  ingestion_run_id bigint references public.pitchapi_ingestion_runs(id),
  created_at timestamptz not null default now(),
  unique (provider, provider_match_id)
);

create index if not exists pitchapi_match_xg_league_date_idx
  on public.pitchapi_match_xg (league, match_date desc);
create index if not exists pitchapi_match_xg_home_team_idx
  on public.pitchapi_match_xg (home_team_id, match_date desc);
create index if not exists pitchapi_match_xg_away_team_idx
  on public.pitchapi_match_xg (away_team_id, match_date desc);

create table if not exists public.pitchapi_team_venue_strength (
  id bigint generated always as identity primary key,
  provider text not null default 'pitchapi' check (provider = 'pitchapi'),
  league text not null,
  team_id text not null,
  team text not null,
  venue text not null check (venue in ('home','away')),
  competition_scope text not null check (competition_scope = 'league_only'),
  xg_for numeric(10,6) not null check (xg_for >= 0),
  xg_against numeric(10,6) not null check (xg_against >= 0),
  games integer not null check (games between 3 and 5),
  observed_at_utc timestamptz not null,
  source_snapshot_sha256 text not null check (source_snapshot_sha256 ~ '^[0-9a-f]{64}$'),
  source_match_ids text[] not null check (cardinality(source_match_ids) between 3 and 5),
  source text not null check (source = 'pitchapi_team_last5'),
  ingestion_run_id bigint references public.pitchapi_ingestion_runs(id),
  created_at timestamptz not null default now(),
  unique (league, team_id, venue, source_snapshot_sha256)
);

create index if not exists pitchapi_team_venue_strength_lookup_idx
  on public.pitchapi_team_venue_strength (league, team_id, venue, observed_at_utc desc);

alter table public.pitchapi_ingestion_runs enable row level security;
alter table public.pitchapi_match_xg enable row level security;
alter table public.pitchapi_team_venue_strength enable row level security;

revoke all on public.pitchapi_ingestion_runs from anon, authenticated;
revoke all on public.pitchapi_match_xg from anon, authenticated;
revoke all on public.pitchapi_team_venue_strength from anon, authenticated;
grant all on public.pitchapi_ingestion_runs to service_role;
grant all on public.pitchapi_match_xg to service_role;
grant all on public.pitchapi_team_venue_strength to service_role;
grant usage, select on all sequences in schema public to service_role;
