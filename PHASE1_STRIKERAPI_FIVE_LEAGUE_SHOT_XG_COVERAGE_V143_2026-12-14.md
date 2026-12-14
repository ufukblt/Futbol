# V143 — StrikerAPI five-league shot-xG coverage and leakage audit
Audit date: 2026-12-14
Phase 1: ACTIVE / HOLD.

## Coverage verified at documentation level
StrikerAPI Data Atlas states shot-location/xG data exists for all five target leagues:
- Premier League: from 2012/13 (about three quarters of matches in first season).
- La Liga: from 2012/13.
- Serie A: from 2012/13.
- Bundesliga: from 2012/13.
- Ligue 1: from 2012/13.
Most leagues are complete from 2013/14, but some seasons have partial shot coverage; xG is null where more than one-fifth of matches have too few shots logged.

Official Data Atlas: https://strikerapi.com/docs/atlas
Shot map endpoint: https://strikerapi.com/docs/get-shot-map
Events endpoint: https://strikerapi.com/docs/get-events

## Feature semantics — critical
- get_events shot object includes shot.xg and shot.xg_point_in_time.
- get_shot_map includes model_version and totals/shots[].xg_point_in_time.
- xg_point_in_time uses a model fitted only on earlier league seasons; it is a point-in-time model-calibration value for historical backtests.
- It does NOT make target-match shot events available before kickoff. All shot events occur during the match and are post-kickoff. They cannot enter that same match's pre-match features or prediction locks.
- For a target fixture, build team form/xG features only from completed prior fixtures whose kickoff and source availability precede the target kickoff.
- Normal xG is refit using current and adjacent seasons and can revalue old shots. Do not use ordinary xG as a leakage-safe backtest feature.
- StrikerAPI xG uses shot distance/angle, header/non-header and penalty conversion rate; it does not model pass quality, defenders, pressure or goalkeeper position. Treat it as a distinct baseline, not ground truth.

## Coverage and data-quality gate
Data Atlas says most five-league shot coverage is complete from 2013/14, but not all seasons/matches. First shot seasons are partial and some competitions/seasons have exceptions. Before ingestion, call get_data_status and get_shot_map/get_events for one fixture in each league; count located shots against match counts by season; preserve nulls; do not fill missing shots with zero.

## Cost plan for smoke test
Free allowance is 500 credits/month. Proposed small test:
1. get_data_status: 1 credit.
2. list_games: 2 credits per league for a small date/season slice.
3. get_shot_map: 10 credits per selected fixture; one per league.
4. get_team_stats: 5 credits per league for one season/team split.
Keep initial test within about 100 credits. This is a proposed budget, not a completed run: no API key or authenticated response is connected.

## Rights and provenance
Terms permit own-model training, research/backtesting and derived commercial outputs while the account is open. Raw data/feed redistribution is prohibited. Provider says it combines public sources and archives but does not publish a source list per dataset, does not provide record-level revision history, and has no SLA. Save every response with local retrieval timestamp, request parameters, SHA-256 and model_version.

## Status
Documentation coverage confirmed; operational ingestion NOT VERIFIED. No API key, no live response, no raw rows. Do not claim Phase 1 xG ingestion complete. Keep source independent from PitchAPI, XGMind, 11footy and OpenPlay.
