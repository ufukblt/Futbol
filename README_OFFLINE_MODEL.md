# Offline model layer

This repository keeps the data collectors separate from the offline forecasting and audit layer.

## Historical source of truth
The canonical 2026/27 workbook is an input artifact, not rewritten by this code. Place a copy at:
`data/2026_27_Futbol_Model_Merkezi_v11_ZAMAN_DUYARLI_TAKIM_GUCU.xlsx`
or pass `--workbook PATH`.

## Offline engine
`offline_model_engine.py` implements three separate research tracks:
- Form: last five completed matches across all venues; team attack × opponent goals conceded divided by the prior league average for the matching venue.
- xG: the same last-five method using xG/xGA and venue-specific league xG averages; unavailable if any required xG observation is missing.
- Both expected-goal rates are bounded to [0.15, 4.0]. Team names are resolved through the workbook's league-scoped `Takim_Adi_Denetimi` keys.
- Harman50: arithmetic 50/50 average of the Form and xG expected-goal rates, only when both exist.

Each match is evaluated chronologically using strictly earlier calendar dates; same-day matches are excluded. Independent Poisson score grids produce exact-score and 1X2 probabilities. Backtest outputs are separated by model. This reproduces the canonical workbook's three v1 walk-forward models on its 385-match sample to four-decimal parity for log loss, Brier and 1X2 accuracy. It does not implement the separate ridge team-strength, Dixon-Coles, time-decay or other research candidates, and parity is not prospective validation or a promotion decision.

Run:
```bash
pip install -r requirements.txt
python offline_model_engine.py --workbook data/2026_27_Futbol_Model_Merkezi_v11_ZAMAN_DUYARLI_TAKIM_GUCU.xlsx
```
Outputs are written to `offline_outputs/`.

For retrospective model comparisons, run `python research_validation.py --workbook PATH`. It splits the canonical walk-forward predictions into three chronological windows, reports per-league sample sizes, paired date-cluster bootstrap intervals, exact-score/top-three hits and top-score probability reliability. Historical windows are diagnostics only; the first 2026/27 window is underpowered for all-five-league gating. The currently calculated exact-score and top-three results are archived in `audits/CORE_V1_EXACT_SCORE_THREE_WINDOW_2026-12-09.json`. Separate team-strength and Dixon-Coles three-window diagnostics, plus a detected time-decay sheet header/value alignment defect, are documented in `audits/ADVANCED_CANDIDATES_THREE_WINDOW_2026-12-09.json`.
### Controlled StrikerAPI team-xG integration

Two distinct StrikerAPI paths exist and must not be conflated:

1. `strikerapi_weekly_probe.py` / `strikerapi_collector.py` legacy team aggregates can include cup matches. They are labelled `league_and_cup_unfiltered` and are rejected by the model's league-only provider loader.
2. `strikerapi_pit_game_crosswalk.py` plus `strikerapi_pit_xg_collector.py` is the newer research path. It requests exact `stage=league` final game IDs, filters history to strictly earlier UTC calendar dates than each target fixture, then collects only `shot.xg_point_in_time` from shot events. It uses exact team IDs and venue-specific last-five aggregates, requiring at least three complete matches at that venue. This path emits `competition_scope=league_only` model inputs.

Run the crosswalk and collector only in a private environment with `STRIKERAPI_API_KEY`; the free monthly allowance is limited, so respect the configured credit caps. Do not upload raw responses, model inputs, or per-team xG values as public repository artifacts. The public probe workflow exposes only non-value coverage metadata.

Example local sequence:
```bash
python strikerapi_pit_game_crosswalk.py --targets fixtures.csv --out /private/pit_crosswalk --last 4 --max-credits 10
python strikerapi_pit_xg_collector.py --games /private/pit_crosswalk/pit_games.csv --out /private/pit_xg --max-credits 120
python offline_model_engine.py --workbook PATH --fixtures fixtures.csv --provider-team-strength /private/pit_xg/model_inputs.json
```

The provider file is accepted only when its schema, exact league/team/venue keys, IDs, xG values, minimum games, observation timestamps and 168-hour freshness checks pass. Fixture rows must carry timezone-aware `kickoff_utc` and `input_cutoff_utc`, with cutoff before kickoff. If a provider input file is supplied but rejected or unmatched, xG remains null; there is no silent fallback to workbook xG. Harman50 is calculated only when Form and xG both exist. This is a team-level research aggregate, not match-level xG, and it remains unapproved for production until prospective evaluation and provider-use review are complete.

Forecast readiness also checks each side's latest strictly-prior match date. By default, if either team's latest match is more than 14 days before the target fixture, the forecast is labelled `STALE_TEAM_HISTORY`; predictions may remain in the draft for diagnosis but are not READY. Override only with an explicitly justified `--max-history-age-days` value.
## Boundaries
- Does not fetch live data.
- Does not change the historical workbook or prior forecasts.
- Does not invent missing xG, lineups, injuries, odds, referee or card information.
- No model is promoted based on retrospective metrics alone.
- Source licenses apply. open-matchday is informational/non-commercial with attribution; 11footy is CC BY-NC 4.0. Review each provider's terms before redistribution or commercial use.

## Tests
`python -m unittest -v test_offline_model_engine.py test_forecast_locker.py test_research_validation.py test_reconcile_fixtures.py test_prospective_pipeline.py`

### League-only point-in-time xG collector (V60)

`strikerapi_pit_xg_collector.py` is the strict alternative to season/team aggregates whose cup scope is unclear. It accepts exact `list_games(stage=league)` rows and fetches shot events, using only `xg_point_in_time`. Each match costs 10 StrikerAPI credits; run budget is capped at 125. It writes sanitized per-match PIT xG and venue-specific last-five team aggregates (minimum three complete matches), with exact IDs, UTC observation timestamps and SHA-256 hashes. Raw provider responses are not stored. The monthly 500-credit free plan supports selective match coverage, not every match in all five leagues. See [SOURCE_CONNECTION_RUNBOOK.md](SOURCE_CONNECTION_RUNBOOK.md) for the exact CSV schema and command. Live credentials and provider responses are still required before model use.

The preparation step is `strikerapi_pit_game_crosswalk.py`: it takes a target fixture CSV (`date,league,home_team,away_team`), calls `list_games(stage=league,status=final)` once per league, and selects recent home history for the target home team plus recent away history for the target away team. Exact normalized team names only; unmatched names are reported, never guessed. Its `pit_games.csv` output feeds `strikerapi_pit_xg_collector.py`. A one-target-per-league slate with four venue matches per team is expected to fit the 500-credit monthly free plan (up to 10 credits for five league queries plus up to 400 credits for shot events), subject to actual unique match count and provider coverage.


### PitchAPI shot-level xG integration (V72)

`pitchapi_xg_normalizer.py` converts private raw collector snapshots into `pitchapi-match-team-xg-v1` records. It reads the documented `data.periods[].shots[]` structure, joins each shot only by exact `team_id` against the match summary's `home_team.id` / `away_team.id`, sums `expected_goals`, and verifies both source payload hashes. A match is rejected if any shot has missing xG, an unknown team ID, malformed period data, unavailable shot data, or a non-finished status. Missing values are never converted to zero.

`pitchapi_team_strength_builder.py` creates venue-specific last-five team xG/xGA inputs from those normalized match records. It requires a target fixture CSV with exact `home_team_id` / `away_team_id`, timezone-aware `kickoff_utc` and `input_cutoff_utc` (cutoff strictly before kickoff), exact league/team names, at least three complete prior venue matches, and source observations no older than 168 hours. Duplicate team/venue entries in one slate, identity conflicts and insufficient history are rejected. It emits `pitchapi-team-strength-input-v1`, which the offline engine accepts as a distinct source from StrikerAPI.

Example (all files and outputs must remain in a private location):
```bash
python pitchapi_xg_normalizer.py --snapshot /private/pitchapi_snapshot --out /private/match_team_xg.json
python pitchapi_team_strength_builder.py --matches /private/match_team_xg.json --fixtures /private/fixtures_with_pitchapi_ids.csv --out /private/model_inputs.json
python offline_model_engine.py --workbook PATH --fixtures /private/fixtures_with_pitchapi_ids.csv --provider-team-strength /private/model_inputs.json
```

The live probe on 2026-12-13 collected 95 five-league matches, 1,965 shots and 1,964 non-null shot xG values. Strict normalization accepted 70 matches and rejected 25: 24 `ANALYTICS_UNAVAILABLE` responses and one incomplete shot-xG match. These counts are coverage diagnostics, not proof of five-match team-history readiness. The current seven-day sample is not sufficient to seed last-five venue aggregates for all teams; historical backfill across the free current/previous-season window and private durable storage are required before production model use.

Raw provider payloads, normalized match xG and model inputs must not be committed to this public repository or exposed as public workflow artifacts. Public workflows print only aggregate coverage counts and delete temporary files.
