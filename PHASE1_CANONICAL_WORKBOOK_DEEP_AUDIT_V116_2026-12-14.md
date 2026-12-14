# PHASE 1 — Canonical workbook deep audit and priority execution checkpoint V116
Date: 2026-12-14
Status: ACTIVE / HOLD — Phase 1 is not closed.

## 1. Canonical workbook re-opened and re-audited locally
File: 2026_27_Futbol_Model_Merkezi_v11_ZAMAN_DUYARLI_TAKIM_GUCU.xlsx
Bytes: 827,342
SHA-256: 20d12d701f64a0117461baedb4227410a090c152de518a07169cceed56e936d2
Read-only audit; source file was not modified.

Mac_Duzeyi:
- 529 match rows.
- Premier League 107; La Liga 124; Bundesliga 88; Serie A 114; Ligue 1 96.
- Date range 2026-08-15 to 2026-11-21.
- 529/529 score pairs and 529/529 paired xG values present.
- 0 duplicate fixture keys using league/date/home/away literal key.
- Sources: 503 Open-Matchday rows; 26 supplemental xGTables/Sportmonks rows.
- Missing shot / shots-on-target counts by match row: Bundesliga 7; La Liga 5; Ligue 1 6; Premier League 7; Serie A 4. Both home and away shot / shots-on-target fields are missing on these rows. Do not impute.
- The workbook xG source sheet attributes all 529 paired xG values to xGTables v1 CSV / Sportmonks. Rights remain UNVERIFIED; keep this xG private legacy research only.

## 2. Critical workbook defect — time-weighted comparison sheet
Sheet: Zaman_Duyarli_Tahminler
- 303 prediction rows.
- Columns Standart 1 / Standart X / Standart 2 fail probability validity on 303/303 rows: at least one value is outside [0,1] and/or the three values do not sum to 1.
- Example first row: [0.3718263, 1.3663069, 1.3670350], sum 3.1051682.
- Columns 120g 1 / 120g X / 120g 2 pass range and sum-to-one checks on 303/303 rows.
- Sheet Kontrol_Donemi_Olasiliklari: all 91 rows pass raw and calibrated probability range/sum checks.
- This is a column/value integrity defect in the workbook output, not proof the underlying model itself is defective. Inspect generating code / cell mapping before correction.
- Do not use the standard-probability columns on Zaman_Duyarli_Tahminler for model comparisons. Do not overwrite or repair the canonical workbook in place. Regenerate a separate version only after tracing the mapping and independently verifying all rows.

## 3. Added automated read-only checker
- Added audit_model_probability_columns.py to check canonical match rows and probability integrity on time-weighted and control-period sheets.
- Local audit confirmed 303/303 standard-probability failures, 0/303 120-day probability failures, and 0/91 control-period probability failures.
- Run this checker against the exact canonical workbook before any model promotion. Workbook remains private and is not committed to GitHub.

## 4. Workflow notification fix / test state
- Daily workflow push trigger removed; workflow_dispatch and scheduled 05:25, 11:25, 17:25, 23:25 UTC triggers retained.
- Added a job-level event guard so a push event cannot execute data collection.
- Python regression workflow run 49283942522 completed SUCCESS on commit 4bf8ab07518e3d5f873f51e0aa128f8e823faf8f.
- Daily workflow push run 49283939581 had zero jobs; it was an empty push-trigger run, not a collector execution. The current default workflow has the guard; next scheduled or manual execution is needed to verify collection.
- No claim is made that the data collector itself is fixed.

## 5. Source retrieval status
- OpenPlay: publisher's Python reader installs, but official release discovery returns HTTP 404 from GitHub API even with GITHUB_TOKEN. No parquet downloaded, no SHA verified, no ingest. Keep BLOCKED until publisher provides a working tag/repo/asset URL or an authorized mirror.
- Football Charts: official docs say free tier is fixtures/results/tables and recent seasons; match xG and closing odds are paid, xG starts 2022, and no shot-level/player xG. Coverage varies by league/season. A free coverage CSV is advertised, but it was not yet downloaded/parsed.
- Sports Data Vault: potentially rich shot-level xG/xGOT, shots, corners, cards and half splits, but terms restrict raw files to single-user internal research. Not approved for public/commercial production without written clarification.
- StrikerAPI: model-vintage-safe xg_point_in_time is not proof of pre-kickoff observation-time; captured_at null records are not PIT eligible.
- PitchAPI: existing match xG snapshots are post-kickoff; exclude them from pre-match historical inputs. Published disclaimer excludes betting integration.
- XGMind: candidate clean view remains uncertified for all historical rows and license/provenance remains unverified.

## 6. Phase 1 remaining blockers
1. Trace and correct the 303-row probability-column mapping in a separate workbook build; re-run all probability and formula checks.
2. Confirm rights for the 529-row legacy xG export or replace it with a rights-cleared source.
3. Resolve OpenPlay upstream asset access or formally exclude it from the required source set.
4. Obtain and parse Football Charts coverage CSV or other independent coverage evidence for each target league-season.
5. Build explicit source-specific match/team crosswalks; no fuzzy matching.
6. Securely place canonical workbook in private-model-vault and verify runner-side SHA-256 fetch. Current bucket had zero objects; connected Supabase actions did not expose object upload.
7. Build true point-in-time pre-match observations and exclude post-kickoff observations.
8. Accumulate 100 genuine immutable prospective forecast locks, at least 20 per league.
9. Complete three untouched chronological prospective evaluation windows with per-league score NLL, Top-1/Top-3, 1X2 log loss, Brier, goal MAE, calibration and date-cluster uncertainty.
10. Keep Form, xG and Harman models separate; do not change coefficients without independent tests.

## 7. Immediate next work order
A. Inspect source code / transformation that generated Zaman_Duyarli_Tahminler and identify exact column mapping defect.
B. Fix separate workbook-generation path and validate 303/303 rows; do not edit canonical file in place.
C. Retry Football Charts coverage CSV retrieval using actual published download link and verify five leagues by season.
D. Resolve OpenPlay with maintainer-confirmed release assets, not repeated guesses.
E. Verify next daily collection run logs, then private workbook fetch, then prospective locks.