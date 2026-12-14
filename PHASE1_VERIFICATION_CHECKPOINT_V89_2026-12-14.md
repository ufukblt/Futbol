# Phase 1 verification checkpoint — V89
Date: 2026-12-14
Status: HOLD — Phase 2 remains blocked.

## 1. OpenPlay public release verification
Sources inspected:
- https://github.com/nlbair/openplay/releases/tag/data-v0.1.0
- https://github.com/nlbair/openplay/blob/main/DATA_DICTIONARY.md
- https://github.com/nlbair/openplay-py/blob/main/src/openplay/_data.py

Verified from public release/source documentation:
- Release tag: data-v0.1.0 (preview).
- 26,547 matches listed in the release; 26,536 are in v1 scope.
- 41.6 million events and 669,404 shots with xG.
- Parquet tables include matches, shots, team_match_stats, player_match_stats, lineups, cards, teams and competitions.
- Release declares CC BY 4.0 and required attribution 'openplay (Noah Bair)'.
- Dictionary identifies scraped_at as page-save time in UTC, xg_model, score_matches_events, status_code and in_v1_scope, plus coverage.csv, known_gaps.csv and data_issues.csv.
- known_gaps.csv lists 1,606 matches without event data; data_issues.csv lists 69 known issues in the inspected dictionary snapshot. These totals must be filtered by in_v1_scope and competition before interpreting five-league coverage.
- Public release summary says the five top leagues are covered from 2014/15 through 2025/26; this is historical only, not 2026/27 live data.

Unresolved:
- Match url fields point to WhoScored match pages. WhoScored upstream rights and commercial/model-training permission have not been independently cleared.
- This session did not download any release asset or run asset checksums. No SHA-256 pass is claimed.
- No OpenPlay rows were ingested into Supabase. public.openplay_match_xg_snapshots does not exist.
- openplay-historical-collect.yml and openplay-historical-ingest.yml are manual-only. Workflow presence is not a successful execution.

Decision: OpenPlay is VERIFIED as a discoverable historical release and PARTIAL as a data candidate; it is NOT verified as downloaded, checksum-passed, rights-cleared or ingested. Keep it out of model inputs until those gates pass.

## 2. Current Supabase counts (live read-only queries)
Project: lkxrcrwvcloqdlwyvbdv
- pitchapi_match_xg_snapshots: 874 rows.
- pitchapi_shot_xg_snapshots: 2,358 rows.
- pitchapi_lineup_snapshots: 16 rows.
- football_forecast_locks: 9 rows.
- openplay_match_xg_snapshots: table absent.

PitchAPI lineup detail:
- Premier League: 4 PREDICTED_BOTH rows.
- La Liga: 4 PREDICTED_BOTH rows.
- Serie A: 8 PREDICTED_BOTH rows.
- Bundesliga: 0 rows.
- Ligue 1: 0 rows.
- All 16 have observed_at_utc < kickoff_utc.
- All 16 have 64-character lineup and match hash strings.
- All 16 contain 11 home and 11 away starters.
- All 16 have home_confirmed=false and away_confirmed=false.
These rows pass structural/time/hash checks but are predicted lineups only. Since lineups are now optional, this does not block Phase 1.

Forecast locks by league:
- Premier League 2 (1 future at query time)
- La Liga 2 (1 future)
- Bundesliga 1 (0 future)
- Serie A 3 (2 future)
- Ligue 1 1 (0 future)
Total 9; target remains 100 genuine prospective locks, minimum 20 per league. Past-kickoff locks are not prospective validation cases.

## 3. Existing automation state
Repository contains OpenPlay collection/import workflows, PitchAPI lineup and live verification workflows, daily-free-snapshot and offline-model-QA. File presence does not prove the latest run succeeded.
No workflow dispatch was initiated because the connected GitHub actions did not expose a workflow-dispatch operation.

## 4. Phase 1 decision update
- Confirmed XI and injury data are optional and are not closure gates.
- No continuous xG polling required.
- Provider tracks remain separate.
- No coefficient changes or lock modifications made.
- OpenPlay release discoverability is no longer a blocker; actual asset download, checksum verification, rights review and archive crosswalk remain blockers.

## 5. Next execution sequence
1. Run the manual OpenPlay collection workflow when a workflow-dispatch capability is available; verify exact release assets and checksums.
2. Filter coverage.csv, known_gaps.csv and data_issues.csv by the five league codes and in_v1_scope; calculate exact league-season coverage.
3. Obtain rights clarification for WhoScored-derived source material and model training before production/commercial use.
4. If rights permit intended research use, import verified paired home/away team-match rows to private Supabase; add provider-specific schema only after inspecting migration design.
5. Retrieve the 529-match workbook from the approved private vault, verify expected byte count and SHA-256, then run provider-specific exact match crosswalk. Do not put workbook in public GitHub.
6. Continue source registry review and lock accumulation; do not backdate or synthesize locks.
7. Close Phase 1 only when defined evidence gates pass.

No Phase 1 closure is claimed.