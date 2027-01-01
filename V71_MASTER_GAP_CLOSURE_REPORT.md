# V71 Master Gap Closure Report
Audit date: 2027-01-02 (Europe/Istanbul, UTC+3)
Branch: `v71/phase1-remaining-gaps-closure-20270102`
Base: V70 commit `0696347f00083396d79ff61c414d9bb2f650d4e6`
Decision: **PHASE 1 HOLD**

## Executive result
V71 made two isolated GitHub Actions workflow hardening changes. It did not run a BSD workflow and does not claim provider tests passed. No Phase 2 transition.

## Verified live evidence
- Supabase project `lkxrcrwvcloqdlwyvbdv` queried with SELECT only.
- 504 forecast locks. All 504 input_cutoff, lock and created timestamps precede kickoff.
- All 504 have a 64-character record hash and non-empty snapshot ID array; these are presence checks, not recomputation.
- Only 75/504 have both team IDs populated.
- Only 75/504 have explicit `history_provenance.latest_observed_at_utc`; all 75 are PitchAPI model locks, and all 75 carry `historical_pit_backtest=NOT_EVALUATED_NO_HISTORICAL_POINT_IN_TIME_CAPTURE`.
- Remaining 429 locks have no explicit source-observation timestamp in the audited JSON field.
- League counts: Bundesliga 90; La Liga 103; Ligue 1 48; Premier League 148; Serie A 115.
- Rights audit: 39 forecast IDs include OpenFootball CC0 + StrikerAPI; StrikerAPI is paid and excluded by project constraints. PitchAPI combined locks 75 are excluded under the provider terms gate. No lock currently meets all six eligibility conditions on the evidence available.
- XGMind archive: 7,756 rows; 918 quarantine; 19 manifest rows; one distinct snapshot hash/blob/commit in the current match table; source_updated_at present on all rows.
- XGMind ingestion range: 2026-12-13 19:31:55 to 2027-01-01 14:00:38 Istanbul. Raw byte payload was not available for recomputation; byte-level SHA-256 remains UNVERIFIED.
- Six forecast integrity audits remain QUARANTINED for conflicting PitchAPI snapshot hashes.

## BSD
Published API Data License v4.0 (effective 2026-10-01) permits internal storage, historical archiving, R&D, backtesting, model development/evaluation and AI/ML input/training. It prohibits raw-data resale/redistribution. It also disclaims suitability for wagering decisions and does not settle third-party upstream rights or expressly confirm this user's betting-oriented use. Written confirmation remains UNVERIFIED; do not promote BSD to production.
- Official docs explain measured vs estimated xG flags and state repeated shot rows can occur in upstream feeds. The documented side/minute/player key is not a globally unique shot ID.
- No fresh BSD sample was run in V71; five-league field matrix remains UNVERIFIED pending a real workflow run and artifacts.

## Source separation
- PitchAPI remains excluded from betting prediction features; preserve historical records and hashes.
- XGMind and 11footy remain separate. XGMind CC-BY-4.0 manifest entries do not alone establish all upstream rights or betting-use permission.
- 11footy CC BY-NC 4.0 remains noncommercial only.

## Verified / partial / unknown
### VERIFIED
- V71 isolated branch exists.
- Both BSD workflow definitions were fetched from V69/V71 and contain workflow_dispatch.
- V71 hardening changes committed to this branch: missing secret now fails; missing summary/artifact now fails; event caps raised to 60 total / 12 per league.
- Supabase counts and the timestamp checks above.

### PARTIALLY VERIFIED
- XGMind row counts, quarantine count, manifest lineage and source_updated_at presence.
- Forecast record hash/snapshot presence.
- BSD license text and provider documentation.

### UNVERIFIED
- Exact main Git tree membership of both workflows: Contents API fetch on main returned 404 for both; V69/V71 branch copies exist. A successful direct Git-tree proof was not available in this audit.
- BSD_API_KEY secret presence, workflow dispatch capability, actual run and artifacts.
- BSD field availability and quality for all five leagues; duplicate-event diagnosis in current sample.
- BSD written confirmation for personal betting-oriented use/upstream rights.
- XGMind byte-level raw payload hash recomputation and historic-vs-current delta reconciliation.
- Per-lock source PIT verification for 504 locks; source observation evidence is explicit for only 75, all PitchAPI.
- >=100 verified locks and >=20 per league: current eligible count 0.
- Independent xG/Harman model walk-forward comparisons and confidence intervals.

## Safety
No Supabase writes, main-branch writes, PR merges, paid API calls, model coefficient changes, 529 archive changes or forecast lock mutations.
