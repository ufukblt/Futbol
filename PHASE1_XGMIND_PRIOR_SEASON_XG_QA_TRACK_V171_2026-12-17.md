# V171 — XGMind 2025/26 prior-season xG QA track

Date: 2026-12-17  
Status: Separate research/QA track. No model promotion. Phase 1 remains OPEN / HOLD.

## Why this track exists

The 2026/27 canonical xG/Harman validation lacks prior-season xG history. The first chronological window therefore has almost no xG/Harman predictions, and Bundesliga has only 16 xG/Harman predictions in the third window.

StrikerAPI `get_team_stats` was tested as a low-cost prior source, but the provider response explicitly states that its season averages include league and cup stages alike. Those snapshots are quarantined from the league-only model.

A season-wide StrikerAPI `get_shot_map` request without a team filter was also tested; the provider returned HTTP 400 because the endpoint requires a team, player or match identifier. The estimate-only request did not charge credits. Per-team or per-match shot-map collection is too expensive for a complete five-league historical backfill under the remaining free allowance.

## XGMind prior-season dataset evidence

Repository:
- https://github.com/ddzyx/xgmind-football-xg-dataset
- File: `data/european_football_xg_matches.csv`
- Pinned commit: `ce718ae2d35190af89f4364026cd234de239ba35`
- DOI: `10.7910/DVN/IJ84J8`
- Dataset-level license declared by the repository/Dataverse: CC BY 4.0.
- Data provider field: `https://xgmind.com`.
- Provider states a 30-day publication lag.

The 2025/26 cohort was independently counted from the pinned CSV using date range 2025-07-01 through 2026-06-30 and exact league/country filters:

| League | Matches | Both xG fields present |
|---|---:|---:|
| Premier League | 379 | 379 |
| La Liga | 379 | 379 |
| Bundesliga | 306 | 306 |
| Serie A | 380 | 380 |
| Ligue 1 | 306 | 306 |
| **Total** | **1,750** | **1,750** |

All match IDs and canonical match keys were unique in the inspected cohort. The 2025/26 slice contains match-level home/away xG and results, not shot-level PIT xG.

## Rights and provenance decision

- CC BY 4.0 is a dataset-level license claim and permits commercial reuse with attribution at that level.
- The README describes the data as compiled from public sports statistics and processed by XGMind, but it does not itemize the upstream raw-data providers or their rights.
- Therefore, the dataset can be used in a separate internal QA/backtest track with attribution, but commercial production training/deployment remains blocked pending written confirmation of the upstream data-rights chain.
- Do not combine this dataset with 11footy, StrikerAPI, PitchAPI, OpenFootball xG or legacy xGTables.

## QA construction rules

The new `prepare_xgmind_prior_qa_workbook.py` builder:
1. Starts from the temporary current-season QA workbook, never the canonical workbook.
2. Pins the 2025/26 XGMind CSV to the commit above and verifies the five-league cohort counts.
3. Appends only 2025/26 XGMind results and xG as historical rows.
4. Clears every 2026/27 xG value in the XGMind QA copy, so the candidate uses only completed prior-season XGMind xG as a static pre-season prior.
5. Preserves missing team history as missing; it does not fill promoted teams with zero or league averages.
6. Verifies canonical workbook SHA-256 is unchanged and writes a separate QA manifest with the source CSV SHA-256, row counts, team coverage and output hash.

The 30-day lag is not used to backfill current-season XGMind values. Only the completed 2025/26 season is used, which ended before the 2026/27 target fixtures. Current-season XGMind xG is excluded entirely from this test.

## Evaluation

Run the existing three-window validation on the XGMind QA copy for 2026/27 target fixtures only. Report Form, xG and Harman50 separately by league and chronological date-cluster window. Require at least 20 predictions per league/window; do not split same-day clusters or change coefficients.

Even if historical coverage and model metrics pass, this does not close the rights gate. The candidate remains QA-only until upstream provenance is confirmed and all other Phase 1 gates pass.

No canonical workbook, model coefficient, forecast lock or audit record was modified.
