alter table public.strikerapi_private_snapshots
  drop constraint if exists strikerapi_private_snapshots_endpoint_check;
alter table public.strikerapi_private_snapshots
  add constraint strikerapi_private_snapshots_endpoint_check
  check (endpoint in (
    'get_data_status','get_schedule','get_availability','get_lineups',
    'get_team_stats','list_games','get_shot_map','openfootball_results'
  ));

alter table public.strikerapi_private_snapshots
  drop constraint if exists strikerapi_private_snapshots_credits_charged_check;
alter table public.strikerapi_private_snapshots
  add constraint strikerapi_private_snapshots_credits_charged_check
  check (credits_charged in (0,1,2,5,10));