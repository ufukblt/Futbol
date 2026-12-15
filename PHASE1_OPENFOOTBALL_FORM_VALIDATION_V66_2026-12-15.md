# V66 — OpenFootball historical results ingestion and Form-only validation
Date: 2026-12-15
Repository: ufukblt/Futbol
Status: HISTORICAL FORM COHORT PASS; Phase 1 overall remains OPEN / HOLD.

## Implementation
- Added `openfootball_historical.py`: downloads five pinned OpenFootball source files for 2025/26, computes SHA-256 per source and output CSV, rejects duplicate fixture keys, and writes only to the supplied output directory.
- Added `validate_openfootball_form_history.py`: evaluates the existing Form implementation on this independent results-only cohort and partitions predictions into three chronological windows using indivisible match-date clusters.
- Added parser and validation tests. Regression workflow now runs tests, downloads the pinned cohort to ephemeral runner storage, and executes the Form-only validation. No match CSV or source payload is committed as repository data.
- The canonical workbook, 529-match archive, forecast locks, model coefficients and provider xG namespaces were not changed.

## Source snapshot
License: CC0-1.0, based on the five upstream repository metadata records. Source commits are pinned in the collector:
- Premier League: `openfootball/england`, commit `6e4993ec11ef5f5951ad0d6406f2c98eafa57c34`
- La Liga: `openfootball/espana`, commit `2a585f770010c88d2bd9875f7ab9ecbcf8a9d5dd`
- Bundesliga: `openfootball/deutschland`, commit `c34532ab6950aa0089ef1c736ffdb8c818c3356f`
- Serie A: `openfootball/italy`, commit `a2397b0ffd9cbbb609c77950f9e496de28f4db99`
- Ligue 1: `openfootball/europe`, commit `63df627f3c87ce71708f016522ea236cf74332c3`

## Ingestion result
- Premier League: 380 matches; source SHA-256 `38c1de56c9e9b6662c7efc1420b7e1fe00dddbb502fe72d8f759e773ba3c093b`
- La Liga: 380 matches; source SHA-256 `baf2a9ae42c4c6a919eb39aa2476f1d44b9d3b18050adfc6386d36ef2a98e956`
- Bundesliga: 306 matches; source SHA-256 `c1858a191c8dddf7cc04014c29c63f401b400af0be4d20329d85af893a6b7e56`
- Serie A: 380 matches; source SHA-256 `a746c3bb7c1c3a90fa54c50d52b7dd3b5ad5f5c440ebcadb044bbc8554c93a82`
- Ligue 1: 306 matches; source SHA-256 `d173d6d5e41ca1f42c1b6b0b4b65fd7eabdd49130867c47dfd3ad2007869d347`
- Total: 1,752 completed match results.
- Normalized CSV SHA-256: `69e0c999ef9f039a13afd9e46529a0ecc7e6b3f519402b5eb69ac7829eb9b6a9`

## Form-only validation
- Predictions scored: 1,607 (the first matches without sufficient strictly prior team history are not scored).
- Overall: log loss 1.201741; Brier 0.712394; 1X2 accuracy 43.62%; exact score 7.84%; top-3 score 23.52%; within-one-goal 51.52%.
- Date-cluster partition: `LEAGUE_SPECIFIC_DATE_CLUSTER_CONTIGUOUS_BALANCED`; same-day split false.
- Window 1 counts: Premier League 117, La Liga 116, Bundesliga 91, Serie A 119, Ligue 1 91.
- Window 2 counts: Premier League 114, La Liga 118, Bundesliga 94, Serie A 115, Ligue 1 93.
- Window 3 counts: Premier League 119, La Liga 115, Bundesliga 94, Serie A 116, Ligue 1 95.
- All 15 league-window counts exceed the 20-match minimum.

## CI evidence
- Successful workflow run: https://github.com/ufukblt/Futbol/actions/runs/49539642610
- Commit: `b48d65dbe9432d7176aa2984ac7c05a8a8e8c9bc`
- Regression suite: 183 tests passed.
- Pinned source download and checksum step: passed.
- Independent Form-only three-window validation: passed.
- Python compile step: passed.

## Limits / no overclaim
- This result validates only retrospective Form scoring on the 2025/26 OpenFootball final-score cohort.
- It does not provide xG, shot-level xG, injuries, odds, predicted or confirmed lineups.
- It does not prove point-in-time availability for any 2025/26 pre-match snapshot.
- It does not replace the current 2026/27 canonical workbook validation, which still has insufficient Bundesliga history for three indivisible date-cluster windows.
- It does not count toward the 100 genuine prospective immutable locks.
- No model is promoted. Phase 1 remains HOLD pending the other data, rights, PIT, lineup, lock and integrity gates.
