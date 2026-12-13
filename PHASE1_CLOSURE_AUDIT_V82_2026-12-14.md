# Phase 1 closure audit — V82
Date: 2026-12-14 (Türkiye)
Status: HOLD — do not enter Phase 2.

## Scope and preservation
- Five leagues: Premier League, La Liga, Bundesliga, Serie A, Ligue 1.
- Continuous/live xG polling is not required for Phase 1 under the user's scope decision. The scheduled PitchAPI xG workflow remains disabled; manual historical verification remains possible.
- Preserve the 529-match canonical workbook and its existing provenance/rights restrictions. Do not copy it into the public repository.
- Preserve all existing forecast locks as immutable records. No backdating, synthetic records, imputation, or model coefficient changes.

## Latest verified database state
Supabase project: lkxrcrwvcloqdlwyvbdv
- `pitchapi_match_xg_snapshots`: 855 rows / 401 distinct provider matches.
- `pitchapi_shot_xg_snapshots`: 1,786 rows / 61 distinct provider matches.
- `pitchapi_lineup_snapshots`: 0 rows / 0 distinct matches.
- `football_forecast_locks`: 9 total (4 future, 5 past at audit time).
- Lineup ingestion runs: 0.
- The 9 forecast locks are preserved; the five past-kickoff records are historical, not prospective validation cases.

## Latest automation evidence
- Python regression workflow run `49177800514` on commit `fe95455ab08df4d6bb057b7d331a7a23d27cbfd7`: SUCCESS. Provider regression tests and Supabase integration-script compilation passed.
- PitchAPI lineup workflow run `49177747527`: FAILURE before normalization/ingestion due provider HTTP 429 `DAILY_QUOTA_EXCEEDED`; provider stated 15,000 daily requests exhausted and reset at 00:00 UTC. No repeated retries should be issued inside an exhausted quota window.
- PitchAPI xG workflow run `49177800554`: SKIPPED as intended after removing its schedule; this prevented xG polling from consuming the quota reserved for lineups.
- ESPN daily snapshot run `49169947879`: SUCCESS as a collection/normalization job. The extracted confirmed lineup count was 0; reasons were 3 `NOT_PRE_KICKOFF` and 4 `OUTSIDE_CONFIRMATION_WINDOW`. This is not a lineup capture success.
- Latest ESPN source-quality report: 1,752 fixtures and 11,132 observations; 0 orphan observations and 0 invalid/missing observation timestamps. These totals do not imply lineup coverage.

## Model validation evidence already available
- Canonical workbook integrity audit V40: 529 rows, 529 unique fixture keys, no invalid rows, no missing paired xG; 29 rows have missing optional shot fields. This validates workbook structure, not upstream truth or source rights.
- Retrospective 529-match offline comparison: Form 359 forecasts, xG 367, Harman50 359; common cohort 359. Harman50 had the best 1X2 accuracy/log loss; xG had the best exact-score and within-one-goal rates. No model promoted.
- Three-window 385-match walk-forward historical audit: window 1 fails the minimum 20 matches per league (Bundesliga only 1); windows 2 and 3 pass. Historical date-cluster intervals do not establish xG superiority; Harman50's log-loss interval is favorable but Brier interval crosses zero. Retrospective only.
- Exact-score three-window audit: 385 matches; top-3 rates Form 24.42%, xG 25.97%, Harman50 26.75%. Window 1 fails per-league coverage. These hit rates are not prospective calibration evidence.
- No prospective promotion is justified by the historical tests.

## Open closure gates — must be satisfied with actual evidence
1. At least one successful real PitchAPI lineup ingestion, with predicted and confirmed statuses kept separate, 11 unique starters per side, valid source hashes, and observed timestamp strictly before kickoff.
2. Verify five-league lineup coverage and report missingness by league. Confirmed-both counts must not be conflated with predicted or mixed records.
3. Reach 100 genuine immutable prospective forecast locks, at least 20 per league. Existing historical locks cannot be backdated or recast as prospective.
4. Complete three untouched chronological prospective evaluation windows with per-league coverage, score NLL, Top-1/Top-3, 1X2 log loss, Brier, goal MAE, calibration and date-cluster uncertainty. Keep Form, historical xG and Harman separate.
5. Retain provider provenance, retrieval timestamps, source hashes and rights status. Historical raw payloads that were deleted cannot be re-hashed; record that gap permanently rather than treating hash-format validation as cryptographic verification.
6. Keep xGTables/Sportmonks xG excluded from new ingestion/redistribution until written permission is established. Keep 11footy separate and non-commercial. Keep PitchAPI internal research/evaluation only pending written clarification for any betting-product/bookmaker integration and upstream rights review.

## Operational next checks
- Let the next scheduled PitchAPI lineup run execute after the provider quota reset; inspect collector logs before any retry.
- Continue the independent ESPN snapshots; only use actual pre-kickoff confirmed XIs within the 12-hour evidence window.
- Re-query Supabase after every successful ingestion and verify row counts, league distribution, status split, timestamps, hashes and duplicates.
- Do not mark Phase 1 complete or start Phase 2 until every closure gate above is evidenced.
