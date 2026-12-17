alter table public.strikerapi_private_snapshots
  drop constraint if exists strikerapi_private_snapshots_endpoint_check;
alter table public.strikerapi_private_snapshots
  add constraint strikerapi_private_snapshots_endpoint_check
  check (endpoint in (
    'get_data_status','get_schedule','get_availability','get_lineups',
    'get_team_stats','get_shot_map','list_games','openfootball_results'
  ));