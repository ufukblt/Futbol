# PHASE 1 — V74 Verified Progress and Source Decisions
**Verified:** 2026-12-13 UTC  
**Status:** HOLD — not signed off; Phase 2/3 transition remains blocked.

## 1. Verified PitchAPI state

### Match-level snapshots
- Successful immutable match snapshot runs: 10, 12 and 13.
- Current match snapshot rows: 855 across those three runs.
- Run 12 (60-day collection): 400 accepted match rows, 4 rejected shot payloads.
- Run 13 (7-day shot-schema verification): 61 accepted match rows, 3 rejected shot payloads.
- Run 11 was a pre-v7 attempt that inserted no snapshot rows because the older deployed Edge Function handled conflicts incorrectly. It caused no mutation or data loss. The subsequent v7/v8 runs succeeded.
- Null shot periods are classified as `SHOT_DATA_UNAVAILABLE`; no xG is imputed or changed to zero.
- PitchAPI is used only as a private internal research source. Its published terms do not grant a licensed betting/broadcast feed; do not resell raw data or represent this pipeline as an approved sportsbook feed.

### Shot-level xG
- Run 13 stored 1,786 individual shot rows across 61 matches.
- 1,786/1,786 expected-goals values and shot-payload hashes are present and valid.
- All 61 matches passed the shot-sum vs match-level xG reconciliation: zero home/away xG mismatches and zero shot-count mismatches.
- npxG/penalty-xG decomposition passed for all 61 matches.
- Shot table has RLS enabled, no anon/authenticated access, service_role INSERT only, and an UPDATE/DELETE rejection trigger.
- A 60-day attempt collected 393 normalized matches and 11,227 shots, but the match-level Supabase POST returned HTTP 413 because the shot array was included in the same request. No rows were written. A split-payload helper now removes shots from the match request and leaves them for separate 500-row batches; regression tests passed. The next 60-day retry stopped during collection with HTTP 429 `DAILY_QUOTA_EXCEEDED` after 848 successful requests, before any Supabase write. No partial database changes occurred. Do not retry before the provider's daily quota reset; the next scheduled run is after 00:00 UTC.

### XGMind append-only history
- Current public-archive snapshot table: 15,202 rows across two 7,601-row source snapshots.
- Latest public archive snapshot SHA-256: `705ea2c9d484356ec9b7afebb23986dfa075142d2b37a6a8781aa5c7518c2a9a`.
- Latest public archive match date: 2026-11-08; this is a historical benchmark, not a fresh current-season feed.
- RLS is enabled; client access is denied; service_role has INSERT-only access; UPDATE/DELETE are blocked by trigger.
- The separate V32/Dataverse XGMind snapshot (`d7fa4511...`) was retrieved 2026-12-04 with latest match 2026-11-28. It exceeded the project's 72-hour freshness gate by 2026-12-07 and must not be treated as live on 2026-12-13.
- XGMind values remain separate from the canonical archive's xG and from PitchAPI/11footy. The V32 529-match xG correlation/MAE comparison measures provider agreement, not prediction accuracy or proof of provider independence.

## 2. Historical archive and 11footy findings

- The V32 audit records 529/529 exact fixture joins to the main archive, zero score mismatches, and complete two-sided XGMind xG for all 529 joined matches. No source xG was overwritten.
- 11footy V34 audit: 500 current-season played matches joined exactly; 500/500 team sheets and starting XIs; 21,523 player-stat rows; both-team shot-xG on 430/500; referee identity on 332/500.
- 11footy was built 2026-11-10 and its played-match data ends 2026-11-08. Its 1,562 player-absence rows are all `kind=unknown` and `certainty=inferred`; they are NOT approved as injury/availability features.
- 11footy licence is CC BY-NC 4.0. Keep it as a separate non-commercial historical research source only. Actual target-match starting XIs are outcomes, never pre-match inputs.
- OpenPlay remains at 0 imported rows. The release API, expanded-assets HTML and direct release-asset attempts returned 404 from GitHub Actions. Its importer remains manual-only; no repeated retry loop.

## 3. Live injury and lineup source decision

- ESPN league injury endpoints returned empty/unknown feeds across the five leagues. Team-scoped soccer endpoints returned empty JSON objects and are disabled to avoid wasteful polling. The collector now makes only five league-level requests and preserves empty feeds as UNKNOWN.
- API-Football is the best free operational candidate found for injuries, lineups and referee fields: the free plan advertises 100 requests/day and 10 requests/minute; injury data refreshes about every four hours; lineups are typically available 20–40 minutes before kickoff. League-season coverage flags must be checked for each of the five leagues before use.
- API-Football is NOT yet approved for model training or public/commercial distribution. Its terms prohibit resale/publication and indicate betting-platform use may require additional licensing; explicit model-training permission is not clear. Keep any future integration private and isolated pending written rights clarification.
- Required credential, if approved: GitHub Actions secret `API_FOOTBALL_API_KEY`. Never place the key in chat or source control.
- 11footy absences and the Transfermarkt-derived `availability-data` candidate are not substitutes for a verified timestamped pre-match injury feed.

## 4. Normalized source coverage

Latest generated report:
- 1,752 fixtures.
- 11,132 normalized observations.
- 0 orphan observations and 0 invalid/missing observation timestamps.
- Open-Matchday fixture coverage is complete; goals are complete; completed-match shots, shots-on-target, corners, cards and fouls generally cover about 93–96% by league.
- ESPN confirmed lineups and injuries remain UNKNOWN/0 verified observations; no absent data is converted to a healthy-player assumption.
- The coverage matrix now labels PitchAPI as `SEPARATE_PRIVATE_STORE`, StrikerAPI as `DISABLED_OPTIONAL_SOURCE`, and manual fields as `MANUAL_SOURCE_MISSING`; these are no longer misleadingly reported as 0% CSV coverage.

## 5. Prospective locks and release gate

- Unique immutable forecast locks: 9/100.
- League counts: Premier League 2, La Liga 2, Serie A 3, Bundesliga 1, Ligue 1 1.
- Post-match audit records: 2; completed results are appended separately and locked forecasts remain unchanged.
- The latest full-window draft run generated 57 fixtures, 44 READY. Four candidate lock payloads were already present and were correctly treated as duplicates; no new unique lock was added in that run.
- The reduced 7-day shot-schema test generated no READY forecasts; this was a deliberately short verification window and is not a model evaluation.
- Release gate remains: at least 100 genuine prospective locks, at least 20 per league, three untouched chronological windows, then exact-score calibration and 1X2 non-inferiority evaluation. Current sample is insufficient.

## 6. Preservation and next actions

- The 529-match archive and model coefficients were not changed.
- Form, XGMind, PitchAPI and 11footy remain independent source/model tracks.
- Next sequence: finish and verify the 60-day shot-level backfill; keep daily immutable snapshots; resolve injury/lineup rights and source access; continue collecting unique pre-kickoff locks; only then run the three-window prospective evaluation.
- **Phase 1 remains HOLD. No Phase 1 sign-off and no Phase 3 transition.**

## Evidence

- PitchAPI verified 7-day shot ingestion: https://github.com/ufukblt/Futbol/actions/runs/49163570565
- 60-day collection with HTTP 413 payload failure: https://github.com/ufukblt/Futbol/actions/runs/49163993716
- 60-day retry stopped at provider daily quota (HTTP 429): https://github.com/ufukblt/Futbol/actions/runs/49164760829
- Match/shot payload split regression tests: https://github.com/ufukblt/Futbol/actions/runs/49164683115
- Python regression tests: https://github.com/ufukblt/Futbol/actions/runs/49163455015
- Source collector tests: https://github.com/ufukblt/Futbol/actions/runs/49163468162
- XGMind archive: https://github.com/ddzyx/xgmind-football-xg-dataset
- XGMind Dataverse: https://doi.org/10.7910/DVN/IJ84J8
- 11footy dataset and licence: https://github.com/fm-devlab/11footy-dataset
- OpenPlay: https://github.com/nlbair/openplay
- API-Football pricing/docs/terms: https://www.api-football.com/pricing ; https://www.api-football.com/documentation-v3 ; https://www.api-football.com/terms
