-- Immutable XGMind archive versions; keep the existing latest-state table unchanged.
create table if not exists public.xgmind_public_archive_match_xg_snapshots (
  id bigint generated always as identity primary key,
  provider text not null default 'xgmind_public_archive' check (provider = 'xgmind_public_archive'),
  provider_match_id text not null,
  match_date date not null,
  season_year integer,
  league_code text,
  league text not null,
  country text,
  round text,
  home_team text not null,
  away_team text not null,
  home_score integer,
  away_score integer,
  half_home_score integer,
  half_away_score integer,
  home_xg double precision,
  away_xg double precision,
  shots_total_home integer,
  shots_total_away integer,
  shots_on_target_home integer,
  shots_on_target_away integer,
  corners_home integer,
  corners_away integer,
  possession_home double precision,
  possession_away double precision,
  result text,
  source_url text not null,
  source_snapshot_sha256 text not null check (source_snapshot_sha256 ~ '^[0-9a-f]{64}$'),
  source_updated_at timestamptz,
  license text not null check (license = 'CC-BY-4.0'),
  attribution text not null check (attribution = 'XG Mind'),
  ingested_at timestamptz not null default now(),
  unique (provider_match_id, source_snapshot_sha256)
);
create index if not exists xgmind_archive_snapshots_match_idx
  on public.xgmind_public_archive_match_xg_snapshots (provider_match_id, source_updated_at desc);
create index if not exists xgmind_archive_snapshots_hash_idx
  on public.xgmind_public_archive_match_xg_snapshots (source_snapshot_sha256);
alter table public.xgmind_public_archive_match_xg_snapshots enable row level security;
revoke all on public.xgmind_public_archive_match_xg_snapshots from anon, authenticated;
grant select, insert on public.xgmind_public_archive_match_xg_snapshots to service_role;
grant usage, select on sequence public.xgmind_public_archive_match_xg_snapshots_id_seq to service_role;
create or replace function public.prevent_xgmind_archive_snapshot_mutation()
returns trigger
language plpgsql
set search_path = ''
as $function$
begin
  raise exception 'XGMIND_ARCHIVE_SNAPSHOT_APPEND_ONLY';
end;
$function$;
drop trigger if exists trg_xgmind_archive_snapshots_immutable on public.xgmind_public_archive_match_xg_snapshots;
create trigger trg_xgmind_archive_snapshots_immutable
before update or delete on public.xgmind_public_archive_match_xg_snapshots
for each row execute function public.prevent_xgmind_archive_snapshot_mutation();

-- Preserve the currently verified archive as the first immutable snapshot.
insert into public.xgmind_public_archive_match_xg_snapshots (
 provider,provider_match_id,match_date,season_year,league_code,league,country,round,
 home_team,away_team,home_score,away_score,half_home_score,half_away_score,
 home_xg,away_xg,shots_total_home,shots_total_away,shots_on_target_home,shots_on_target_away,
 corners_home,corners_away,possession_home,possession_away,result,source_url,
 source_snapshot_sha256,source_updated_at,license,attribution,ingested_at
)
select provider,provider_match_id,match_date,season_year,league_code,league,country,round,
 home_team,away_team,home_score,away_score,half_home_score,half_away_score,
 home_xg,away_xg,shots_total_home,shots_total_away,shots_on_target_home,shots_on_target_away,
 corners_home,corners_away,possession_home,possession_away,result,source_url,
 source_snapshot_sha256,source_updated_at,license,attribution,ingested_at
from public.xgmind_public_archive_match_xg
where source_snapshot_sha256 is not null
on conflict (provider_match_id,source_snapshot_sha256) do nothing;
