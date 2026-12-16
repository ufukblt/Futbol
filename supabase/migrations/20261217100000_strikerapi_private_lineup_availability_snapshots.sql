create table if not exists public.strikerapi_private_snapshots (
  id bigint generated always as identity primary key,
  ingestion_run_id uuid not null,
  endpoint text not null check (endpoint in ('get_data_status','get_schedule','get_availability','get_lineups')),
  league text check (league is null or league in ('Premier League','La Liga','Bundesliga','Serie A','Ligue 1')),
  identity text not null,
  kickoff_utc timestamptz,
  retrieved_at_utc timestamptz not null,
  request_params jsonb not null check (jsonb_typeof(request_params)='object'),
  http_status integer not null check (http_status=200),
  credits_charged integer not null check (credits_charged in (1,2,5,10)),
  canonical_payload text not null,
  payload_sha256 text not null check (payload_sha256 ~ '^[0-9a-f]{64}$'),
  payload_bytes integer not null check (payload_bytes > 0),
  created_at timestamptz not null default now(),
  unique (endpoint, identity, retrieved_at_utc, payload_sha256),
  check (endpoint <> 'get_lineups' or (kickoff_utc is not null and kickoff_utc > retrieved_at_utc))
);
create index if not exists strikerapi_private_snapshots_league_time_idx
  on public.strikerapi_private_snapshots (league, retrieved_at_utc desc);
create index if not exists strikerapi_private_snapshots_match_idx
  on public.strikerapi_private_snapshots (identity, retrieved_at_utc desc)
  where endpoint='get_lineups';
alter table public.strikerapi_private_snapshots enable row level security;
revoke all on public.strikerapi_private_snapshots from anon, authenticated;
grant select, insert on public.strikerapi_private_snapshots to service_role;
grant usage, select on sequence public.strikerapi_private_snapshots_id_seq to service_role;
create or replace function public.prevent_strikerapi_private_snapshot_mutation()
returns trigger language plpgsql set search_path = ''
as $function$
begin
  raise exception 'STRIKERAPI_PRIVATE_SNAPSHOT_APPEND_ONLY';
end;
$function$;
drop trigger if exists trg_strikerapi_private_snapshots_immutable on public.strikerapi_private_snapshots;
create trigger trg_strikerapi_private_snapshots_immutable
before update or delete on public.strikerapi_private_snapshots
for each row execute function public.prevent_strikerapi_private_snapshot_mutation();