# Phase 1 remediation — V79
Date: 2026-12-14 (Türkiye)
Status: HOLD — remediation work started; no unsupported completion claim.

## Fresh source-document review
PitchAPI's current documentation and terms were checked on 2026-12-14:
- Free plan: 15,000 requests/day, 600/minute, and access to all endpoints for current and previous season.
- Shots endpoint: per-shot `expected_goals`; shot data is grouped by period and xGOT may be absent/null.
- Lineups endpoint: each side has a `confirmed` boolean. False means prediction; true means confirmed or actual. Never infer confirmation from timing.
- Terms page says (last updated 2026-12-11) PitchAPI imposes no field-of-use restriction on returned data, including commercial/internal use and redistribution. It also explicitly says it does not claim ownership of third-party competition data. Therefore this is not a blanket grant of underlying league/club rights; keep provenance and any upstream-rights caveat in the source register.
- This current terms wording supersedes the older V66/V71 notes that described PitchAPI as excluded from betting use. Recheck terms at each material release.

Official references:
- https://pitchapi.dev/docs
- https://pitchapi.dev/docs/shots
- https://pitchapi.dev/docs/lineups
- https://pitchapi.dev/terms
- https://pitchapi.dev/pricing

## Changes made in this remediation
1. `pitchapi_collector.py` now supports an explicit fixture status filter: `all`, `played`, or `upcoming`. Default remains `all` for backward compatibility.
2. `.github/workflows/pitchapi-lineup-snapshots.yml` now requests only `upcoming` fixtures. This avoids spending lineup requests on already-played fixtures and keeps the lineup window focused.
3. The lineup workflow now reports `CONFIRMED_BOTH`, `PREDICTED_BOTH`, and `MIXED` counts separately, so predictions cannot be mistaken for official XIs.
4. `test_pitchapi_collector.py` now tests the upcoming query parameter and rejects invalid status filters.\n5. `lock_xgmind_drafts.py` now rejects xG inputs older than 14 days and stamps `created_at_utc` with the actual lock execution time instead of backdating it to the input cutoff. Regression tests cover both conditions.

## Evidence still required
- Regression workflow after these changes must complete successfully.
- The next scheduled/manual PitchAPI xG run must pass the raw manifest SHA-256 and byte-count gate and produce real non-null shot xG.
- The next lineup run must show actual response/rejection counts. A successful job with zero lineups is not a lineup data success.
- Predicted lineups and confirmed lineups must remain distinct. Only `CONFIRMED_BOTH` counts toward confirmed-XI coverage.
- Current database baseline before this remediation: match xG snapshots 855; shot xG rows 1,786; lineup snapshots 0; forecast locks 9; XGMind historical match xG 7,601.
- The 1,786 shots cover 61 distinct matches in the latest V78 audit; 60-day shot-level coverage remains unverified.
- Forecast locks remain 9/100 (20 per league target). No backdated or fabricated locks. The private Library file `V64_XGMIND_DRAFT_FORECASTS_2026-12-13.xlsx` contains 119 fixtures still future at the 2026-12-14 check (PL 47, Serie A 29, La Liga 22, Bundesliga 12, Ligue 1 9), but their source xG ages are 15–23 days. They are stale under the 14-day gate and must not be counted as eligible prospective locks.
- The canonical workbook `2026_27_Futbol_Model_Merkezi_v11_ZAMAN_DUYARLI_TAKIM_GUCU.xlsx` and the QA archive `FUTBOL_MODEL_XGMIND_TAMAMLANDI_QA_V1.xlsx` were found in the user's private Library and inspected in-session. The v11 workbook contains 529 completed-match rows in its match-level archive, but its xG source is recorded as xGTables/Sportmonks with unresolved reuse/storage rights. Do not copy that workbook or its rows into GitHub/Supabase until permission is clarified. The QA archive has a separate XGMind CC BY 4.0 source cohort. The files remain private; no raw workbook was committed.
- Historical raw provider payloads already deleted cannot be rehashed. Keep this as an unrecoverable historical evidence gap, not a pass.
- Rights/provenance for third-party competition data must be reviewed separately from PitchAPI's own terms.

## Acceptance sequence
A. Pass automated regression tests.
B. Obtain a real xG scheduled run with manifest verification, non-null shot rows, and five-league counts.
C. Obtain lineup snapshots; report predicted and confirmed separately; require 11 unique starters per side and a pre-kickoff timestamp.
D. Establish repeatable multi-day xG freshness/coverage and private raw retention.
E. Securely connect the canonical workbook and resume genuine prospective locks to 20 per league.
F. Complete chronological holdout evaluation with Form, xG, and Harman independent, including NLL, Top-1/Top-3, 1X2 log loss, Brier, goal MAE, league/freshness cohorts, and date-cluster uncertainty.

Phase 1 remains HOLD until every required gate has actual evidence.
