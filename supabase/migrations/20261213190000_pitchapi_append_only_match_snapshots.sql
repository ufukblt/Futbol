-- Immutable per-ingestion PitchAPI match snapshots.
-- Existing public.pitchapi_match_xg rows are deliberately left untouched.
create table if not exists public.pitchapi_match_xg_snapshots (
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
  ingestion_run_id bigint not null references public.pitchapi_ingestion_runs(id),
  created_at timestamptz not null default now(),
  home_npxg numeric(10,6),
  away_npxg numeric(10,6),
  home_penalty_xg numeric(10,6),
  away_penalty_xg numeric(10,6),
  home_xgot numeric(10,6),
  away_xgot numeric(10,6),
  npxg_complete boolean not null default false,
  xgot_complete boolean not null default false,
  home_goals integer,
  away_goals integer,
  score_complete boolean not null default false,
  unique (provider, provider_match_id, ingestion_run_id)
);

create index if not exists pitchapi_match_xg_snapshots_latest_idx
  on public.pitchapi_match_xg_snapshots (provider, provider_match_id, observed_at_utc desc, ingestion_run_id desc);
create index if not exists pitchapi_match_xg_snapshots_team_idx
  on public.pitchapi_match_xg_snapshots (league, home_team_id, kickoff_utc desc);
create index if not exists pitchapi_match_xg_snapshots_away_team_idx
  on public.pitchapi_match_xg_snapshots (league, away_team_id, kickoff_utc desc);

alter table public.pitchapi_match_xg_snapshots enable row level security;
revoke all on public.pitchapi_match_xg_snapshots from anon, authenticated;
grant select, insert on public.pitchapi_match_xg_snapshots to service_role;
grant usage, select on sequence public.pitchapi_match_xg_snapshots_id_seq to service_role;

create or replace function public.prevent_pitchapi_match_xg_snapshot_mutation()
returns trigger
language plpgsql
set search_path = ''
as $function$
begin
  raise exception 'PITCHAPI_SNAPSHOT_APPEND_ONLY';
end;
$function$;

drop trigger if exists trg_pitchapi_match_xg_snapshots_immutable on public.pitchapi_match_xg_snapshots;
create trigger trg_pitchapi_match_xg_snapshots_immutable
before update or delete on public.pitchapi_match_xg_snapshots
for each row execute function public.prevent_pitchapi_match_xg_snapshot_mutation();

create or replace view public.pitchapi_team_venue_strength_ready as
with latest_matches as (
  select distinct on (m.provider, m.provider_match_id) m.*
  from public.pitchapi_match_xg_snapshots m
  where m.xg_complete is true
  order by m.provider, m.provider_match_id, m.observed_at_utc desc, m.ingestion_run_id desc, m.id desc
),
appearances as (
  select m.league, m.home_team_id as team_id, m.home_team as team, 'home'::text as venue,
         m.home_xg as xg_for, m.away_xg as xg_against,
         m.home_npxg as npxg_for, m.away_npxg as npxg_against,
         m.npxg_complete, m.provider_match_id, m.kickoff_utc, m.observed_at_utc
  from latest_matches m
  where m.match_status in ('finished','ended','full_time')
  union all
  select m.league, m.away_team_id, m.away_team, 'away'::text,
         m.away_xg, m.home_xg, m.away_npxg, m.home_npxg,
         m.npxg_complete, m.provider_match_id, m.kickoff_utc, m.observed_at_utc
  from latest_matches m
  where m.match_status in ('finished','ended','full_time')
),
ranked as (
  select a.*, row_number() over (
    partition by a.league,a.team_id,a.venue
    order by a.kickoff_utc desc,a.provider_match_id desc
  ) as rn
  from appearances a
),
last_games as (
  select * from ranked where rn <= 5
),
aggregated as (
  select last_games.league,last_games.team_id,max(last_games.team) as team,last_games.venue,
         avg(last_games.xg_for)::numeric(10,6) as xg_for,
         avg(last_games.xg_against)::numeric(10,6) as xg_against,
         count(*)::integer as games,
         max(last_games.observed_at_utc) as observed_at_utc,
         array_agg(last_games.provider_match_id order by last_games.kickoff_utc desc,last_games.provider_match_id desc) as source_match_ids,
         encode(digest(string_agg(
           (((((last_games.provider_match_id || ':'::text) || last_games.kickoff_utc::text) || ':'::text)
             || last_games.xg_for::text) || ':'::text) || last_games.xg_against::text,
           '|'::text order by last_games.kickoff_utc desc,last_games.provider_match_id desc
         ),'sha256'::text),'hex'::text) as source_snapshot_sha256,
         avg(last_games.npxg_for) filter (where last_games.npxg_complete is true)::numeric(10,6) as npxg_for,
         avg(last_games.npxg_against) filter (where last_games.npxg_complete is true)::numeric(10,6) as npxg_against,
         count(*) filter (where last_games.npxg_complete is true)::integer as npxg_games
  from last_games
  group by last_games.league,last_games.team_id,last_games.venue
  having count(*) between 3 and 5
)
select 'pitchapi'::text as provider,league,team_id,team,venue,'league_only'::text as competition_scope,
       xg_for,xg_against,games,observed_at_utc,source_snapshot_sha256,source_match_ids,
       'pitchapi_team_last5'::text as source,npxg_for,npxg_against,npxg_games
from aggregated;

grant select on public.pitchapi_team_venue_strength_ready to service_role;

-- Bootstrap the append-only history with the already verified first snapshot.
-- This copies rows; it does not update or delete the legacy source table.
insert into public.pitchapi_match_xg_snapshots (
  provider,provider_match_id,league_id,league,match_date,kickoff_utc,match_status,
  home_team_id,home_team,away_team_id,away_team,home_xg,away_xg,home_shots,away_shots,
  shots_total,observed_at_utc,shot_payload_sha256,match_payload_sha256,xg_complete,
  ingestion_run_id,created_at,home_npxg,away_npxg,home_penalty_xg,away_penalty_xg,
  home_xgot,away_xgot,npxg_complete,xgot_complete,home_goals,away_goals,score_complete
)
select
  provider,provider_match_id,league_id,league,match_date,kickoff_utc,match_status,
  home_team_id,home_team,away_team_id,away_team,home_xg,away_xg,home_shots,away_shots,
  shots_total,observed_at_utc,shot_payload_sha256,match_payload_sha256,xg_complete,
  ingestion_run_id,created_at,home_npxg,away_npxg,home_penalty_xg,away_penalty_xg,
  home_xgot,away_xgot,npxg_complete,xgot_complete,home_goals,away_goals,score_complete
from public.pitchapi_match_xg
on conflict (provider,provider_match_id,ingestion_run_id) do nothing;
