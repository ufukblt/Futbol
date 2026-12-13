# PHASE 1 PROGRESS V75 — 2026-12-14

## Status
**PHASE 1: HOLD.** No model promotion, no coefficient changes, no Phase 2/3 transition.

## 1. Canonical workbook recovered and audited
- Located the canonical workbook in the user's Library: `2026_27_Futbol_Model_Merkezi_v11_ZAMAN_DUYARLI_TAKIM_GUCU.xlsx`.
- Audited a read-only materialized copy; original Library file was not modified and was not copied into the public GitHub repository.
- File size: 827,342 bytes. SHA-256: `20d12d701f64a0117461baedb4227410a090c152de518a07169cceed56e936d2`.
- `Mac_Duzeyi`: 529 match rows, 529 unique archive keys; date range 2026-08-15 through 2026-11-21.
- League rows: Premier League 107; La Liga 124; Serie A 114; Bundesliga 88; Ligue 1 96.
- Scores and paired home/away xG: 529/529. Shots and shots-on-target: 500/529; 29 matches have missing shot fields. Missing values remain missing.
- Historical walk-forward sheet: 1,155 rows representing 385 fixtures x 3 model tracks. These are historical evaluations, not 100 prospective immutable locks.
- 22 November model forecast sheet: 48 forecast rows; no evidence in that sheet of per-match immutable pre-kickoff hashes/timestamps. Do not count these as prospective locks.
- API sheets `API_Fikstur`, `API_Sakatliklar`, `API_Oranlar`, and `API_Ilk11` each contain zero data rows.
- Provenance needs correction before reuse: the `Mac_Duzeyi.Kaynak` field has 503 Open-Matchday rows and 26 xGTables/Sportmonks complementary rows, while `xG_Kaynak_Kapsam` attributes all 529 paired xG rows to xGTables/Sportmonks. Do not infer field-level provenance from a single generic source column. Preserve the workbook and add a separate audited match-source / xG-source mapping in a future derivative.

## 2. Source-rights decision: xGTables / Sportmonks
- The workbook's current-season xG coverage is complete structurally, but its 2026/27 xG provenance is attributed to xGTables / Sportmonks.
- xGTables' current data page says 2026/27 figures come from Sportmonks and are not available to download or collect automatically.
- Sportmonks terms state that reproduction, transfer, distribution, or storage of its data requires prior written consent; its site materials are limited to personal, non-commercial use absent permission.
- Decision: **do not ingest more xGTables/Sportmonks xG or redistribute the existing source payload** until a suitable written licence/permission is confirmed. Do not delete or overwrite the existing 529-match archive. Keep the existing data isolated and label its source-rights status `UNVERIFIED / NOT CLEARED FOR REDISTRIBUTION`.

## 3. Independent source matrix
- **Open-Matchday:** useful for 2026/27 fixtures, scores and available aggregate match stats across the five leagues. Its stated terms are informational/non-commercial with attribution; provider rights still apply. It does not supply xG, lineups, injuries or odds. Keep nulls as nulls.
- **XGMind public archive:** CC BY 4.0 with attribution; the open xG archive is deliberately distributed with a 30-day lag. Use as a separate historical research track, not as a fresh live source under the project's 72-hour freshness gate. Latest checked sync shown by the source was 2026-12-09.
- **11footy:** separate CC BY-NC 4.0 research dataset. The audited V34 snapshot had 500 exact current-season match joins and both-team shot-xG for 430/500; its 1,562 absence records are unknown/inferred and not injury evidence. The inspected dataset build was 2026-11-10 and played-match data ended 2026-11-08. Do not mix it with XGMind or PitchAPI.
- **OpenPlay:** its published historical event dataset covers the five leagues through 2025/26, with shot-level xG, but does not solve 2026/27 live coverage. The Python package's configured data repository/release endpoint returned 404 during verification; keep the importer disabled rather than repeating blind retries. Reassess only when a reachable release and dataset licence are verified.
- **API-Football Free:** conditional candidate for fixtures, injuries, lineups, referee and odds. Published free quota: 100 requests/day and 10/minute. Coverage flags must be checked for every league/season. Terms do not clearly grant model-training rights and restrict resale/publication; betting-platform use may require additional licensing. Do not activate without written rights clarity. If approved, key belongs only in GitHub Actions secret `API_FOOTBALL_API_KEY`, never in chat or source control.
- **ESPN:** current collector returns empty/unknown injury feeds; no verified injury or confirmed lineup observations. Empty remains UNKNOWN, not healthy/available.

## 4. Pipeline and lock gates
- Latest source-quality report: 1,752 fixtures, 11,132 normalized observations, zero orphan observations, zero invalid/missing observation timestamps.
- PitchAPI private store remains separate: 855 match snapshots and 1,786 shot-level rows from the successful 7-day verification; shot xG hashes and match-level sums passed for those 61 matches.
- The fixed 60-day match/shot payload split is in place. The 60-day attempt previously stopped on daily quota before any database write.
- A guarded one-time push trigger was added to the PitchAPI workflow because no scheduled PitchAPI run was visible in the recent run history. The test run `49165822451` failed immediately with HTTP 429 `DAILY_QUOTA_EXCEEDED`; the provider response said the quota would reset at 00:00 UTC. Collection did not proceed and no Supabase writes occurred. Do not retry before the reset; the existing 03:15 UTC schedule is after the reset.
- The scheduled daily snapshot run `49079193912` completed successfully, but its logs explicitly show `LOCKING_SKIPPED`: the canonical workbook is not present under repository `data/`. This is intentional; do not publish the user's workbook into the public repository as a workaround.
- Unique immutable prospective locks remain 9/100: Premier League 2, La Liga 2, Serie A 3, Bundesliga 1, Ligue 1 1. Post-match audits: 2.
- Release gate remains 100 unique genuine prospective locks, at least 20 per league, three untouched chronological windows, followed by exact-score calibration and 1X2 non-inferiority.

## 5. Next actions in order
1. After the provider quota reset, verify the scheduled PitchAPI run and the match/shot row counts. If successful, reconcile all 60-day shot rows, verify per-match sums and hashes, and append a new report; do not overwrite previous snapshots.
2. Keep source provenance field-specific: match results source, xG source, shot source, and retrieval timestamp must be separate fields.
3. Resolve xGTables/Sportmonks rights or exclude that xG source from new production inputs. Preserve historical archive untouched.
4. Resolve an approved current-season injury/lineup source. API-Football remains conditional on key and rights; ESPN remains UNKNOWN.
5. Continue collecting real pre-kickoff locks, five leagues balanced, until 100 unique records and the three-window evaluation gate are met.

## Evidence
- Canonical workbook is held in the user's Library; it was inspected read-only and not published to this public repository.
- PitchAPI 7-day verified ingestion: https://github.com/ufukblt/Futbol/actions/runs/49163570565
- PitchAPI 60-day quota failure before ingestion: https://github.com/ufukblt/Futbol/actions/runs/49164760829
- One-time post-reset test also stopped before collection due daily quota: https://github.com/ufukblt/Futbol/actions/runs/49165822451
- Daily snapshot lock-skip evidence: https://github.com/ufukblt/Futbol/actions/runs/49079193912
- XGMind: https://github.com/ddzyx/xgmind-football-xg-dataset
- 11footy: https://github.com/fm-devlab/11footy-dataset
- Open-Matchday: https://github.com/oladeeayo/open-matchday
- OpenPlay: https://github.com/nlbair/openplay
- xGTables data/source terms: https://www.xgtables.io/data/ ; https://www.xgtables.io/sources/
- Sportmonks terms: https://www.sportmonks.com/terms-of-service/
- API-Football: https://www.api-football.com/pricing ; https://www.api-football.com/documentation-v3 ; https://www.api-football.com/terms


## 6. Registry implementation and verification
- Added `source_rights_registry.csv` with 9 independent source records, explicit rights/freshness/operational gates, and a separate decision per provider.
- Added `test_source_rights_registry.py` and included it in the Python regression workflow.
- CSV structure was checked: 15 columns in the header and all 9 source rows.
- Regression workflow `49166093110` passed: 153 tests, including all four source-rights registry tests and the source-quality report tests.
- Registry does not promote blocked or conditional providers; it records them as blocked/conditional until evidence changes.
