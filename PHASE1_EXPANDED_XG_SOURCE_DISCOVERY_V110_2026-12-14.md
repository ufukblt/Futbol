# PHASE 1 — Expanded xG source discovery V110
Date: 2026-12-14

## Why V109 was insufficient
V109 underweighted StrikerAPI and did not fully separate (a) provider xG, (b) point-in-time xG for backtests, (c) source revision history, and (d) commercial/model-training rights. This addendum corrects that gap.

## New high-priority source: StrikerAPI
Official docs: https://strikerapi.com/docs
Timing and rights: https://strikerapi.com/docs/timing-and-rights
Usage rights: https://strikerapi.com/docs/usage-rights
- Coverage explicitly lists all five target leagues: Premier League, La Liga, Serie A, Bundesliga and Ligue 1.
- Historical events and shot locations/xG from 2012/13, with most leagues complete from 2013/14; events endpoint includes shots, fouls, corners and xG. Shot-map endpoint provides located shots and xG.
- Free plan: 500 credits/month; endpoints have credit costs (events and shot map cost 10 credits each). This is a constrained validation allowance, not bulk-scale free ingestion.
- Important field distinction: ordinary `xg` is season-refitted and may use later seasons' outcomes. `xg_point_in_time` is fitted only on earlier league seasons and is the documented backtest field. Use only the latter for historical walk-forward experiments.
- Rights page explicitly permits storing, research, backtesting, training own models and commercial derived products while account is open; raw dataset/feed/API redistribution is prohibited. Terms are stated to apply to free and paid plans.
- Major limitation: provider does not publish source list per dataset, has best-effort accuracy, no SLA, and no record revision history. Corrections overwrite records. Our own immutable capture layer must preserve every response/hash/timestamp.
- Decision: promote to PRIORITY-1 validation candidate, not yet production-approved. Verify exact field presence and timestamp semantics by querying all five leagues; store source-native fields and keep xg vs xg_point_in_time separate. Do not redistribute raw data.

## Revised source classification
| Source | Historical shot xG | Point-in-time/backtest xG | Five leagues | Rights posture | Decision |
|---|---|---|---|---|---|
| StrikerAPI | Yes, from 2012/13; mostly complete 2013/14 onward | Explicit `xg_point_in_time` documented | Yes | Model training and commercial derived products allowed; no raw redistribution; account must remain open for live product | Priority validation candidate |
| OpenPlay | Yes, 2014/15–2025/26; 669,404 shots claimed | No pre-match PIT feature established | Yes | Release claims CC BY 4.0; verify upstream rights and release integrity | Historical benchmark candidate |
| StatsBomb Open Data | Shot/event data in selected competitions | Can train own xG model chronologically if data scope permits | Partial/selective | Public research use; do not assume commercial rights | Research benchmark |
| Understat | Yes, shot-level | No official PIT field identified | Yes | Underlying data license unclear | Do not automate pending permission |
| PitchAPI | Yes, current/previous season on free tier | No historical PIT archive guarantee; live capture can be prospective | Yes (77 competitions) | Provider page explicitly says not licensed for betting integration | Do not use in betting integration; research/technical test only |
| XGMind | Match-level only | No demonstrated PIT archive | Broad archive; requires competition cleaning | CC BY 4.0 claim but upstream provenance unresolved | Quarantine / benchmark only |
| 11footy | Yes, shot xG | No PIT field established | Yes | CC BY-NC 4.0 | Exclude commercial training |

## Additional technical implications
1. StrikerAPI's `xg_point_in_time` is a material new candidate for walk-forward backtesting. Validate whether it is returned on each shot/event and whether team aggregates can be reconstructed exactly.
2. Because StrikerAPI overwrites corrected records and exposes no revision history, capture raw API responses immediately with UTC retrieval timestamp, request parameters, schema version, SHA-256, provider match ID and kickoff timestamp. This creates our own immutable observation history; it cannot recreate older provider states.
3. For prospective forecasts, take multiple scheduled pre-kickoff snapshots and enforce `captured_at_utc < kickoff_utc`. Keep predicted lineups separate from confirmed lineups.
4. Use one xG namespace per provider: `strikerapi_xg`, `strikerapi_xg_point_in_time`, `openplay_xg`, `statsbomb_xg`, `pitchapi_xg`, `xgmind_xg`. Never average or merge provider xG without a separately tested calibration layer.
5. Free StrikerAPI quota (500 credits/month) is enough for a small validation sample, not the required 100+ lock collection and comprehensive 5-league archive extraction. Need calculate exact credits and test before scheduling.

## Next validation sequence
- Call `get_data_status` and inspect freshness for all five leagues.
- For each league, sample one historical match and one upcoming fixture; query `get_game`, `get_events`, `get_shot_map`, and inspect whether `xg_point_in_time` is present on shots and/or only aggregates.
- Compare event shot counts to shot-map counts and reconstructed team xG totals; preserve missing values.
- Record free-credit consumption, rate limits, last-updated times, and match coverage per season.
- Confirm that `xg_point_in_time` is available for all five leagues and all historical seasons in the intended test windows.
- Build a source-specific adapter only after schema and rights gates pass.

## Official sources consulted
- StrikerAPI API docs: https://strikerapi.com/docs
- StrikerAPI timing and rights: https://strikerapi.com/docs/timing-and-rights
- StrikerAPI usage rights: https://strikerapi.com/docs/usage-rights
- PitchAPI API scope: https://pitchapi.dev/football-data-api
- PitchAPI xG endpoint: https://pitchapi.dev/xg-api
- OpenPlay release: https://github.com/nlbair/openplay/releases/tag/data-v0.1.0
- StatsBomb Open Data: https://github.com/hudl/open-data
- 11footy dataset: https://github.com/fm-devlab/11footy-dataset

## Gate
StrikerAPI is the strongest newly identified candidate, but no API sample has yet been executed in this addendum. Phase 1 remains HOLD until all five league tests, point-in-time checks, immutable capture tests, 100 genuine prospective locks and walk-forward validations pass.