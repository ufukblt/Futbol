# V74 OpenPlay xG and Data Quality Audit
Date: 2027-01-02 (Europe/Istanbul, UTC+3)
Status: SCHEMA_DOCUMENTED — RAW_VALUE_TESTS_UNVERIFIED

## Documented schema
The data dictionary describes:
- `events`: match_id, event_id, event_id_sub, team_id, player_id, type, outcome, x, y, minute, second, expanded_minute, period, xg, body_part, play_pattern and qualifier fields.
- `shots`: match_id, event_id, event_id_sub, team_id, player_id, result, is_goal, is_own_goal, is_on_target, is_blocked, is_penalty, is_shootout, body_part, play_pattern, shot_zone, x, y, distance_m, visible_angle, xg, assist fields and xg_model.
- `matches`: match IDs, date, kickoff (source local time), team IDs/names, scores, n_events, n_shots, xg_model and scraped_at.
- `lineups`: match/team/player IDs, position, starter/played flags and player participation information.

The dictionary declares 669,404 shot rows and 52 columns. It documents `xg` as the OpenPlay xG model output; it also says own goals and shots from a team's own half have no xG. The events table shows xg populated on 2% of all events, consistent with xG being a shot-specific field.

## Important caveats
- The README says every shot has xG, while the data dictionary notes exceptions for own goals and shots from the team's own half. Actual missing-xG count and rate must be measured from release files.
- `is_big_chance` is documented as drifting upward over years and should be treated cautiously.
- `event_id` is not globally unique in all cases; `event_id_sub` and row order are needed for disambiguation.
- Event qualifier columns can vary by competition-season.
- The data dictionary says own goals and shots from a team's own half have no xG.
- The dataset includes penalty shootout kicks; these must be excluded from normal-time team xG and prediction features where appropriate.

## Not yet verified from raw data
- xG numeric range, null rate and finite values;
- xG sum reconciliation between shots, team-match and player-match tables;
- penalty and non-penalty xG split;
- open-play versus set-piece splits;
- duplicate shot/event rates;
- team/player identity consistency;
- whether the xG model is stable and comparable across seasons.

## Decision
Do not train or score a production model from OpenPlay until raw Parquet assets are obtained and these tests are independently run. Keep OpenPlay's xG isolated from XGMind, 11footy and all other providers.
