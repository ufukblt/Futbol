# Phase 1 Verification Update V171 — 2026-12-26

## Executive decision

**Phase 1 remains HOLD. Phase 2 is not authorized.**

This update records two completed verification repairs and the current remaining release gates. It does not promote any model, change coefficients, or modify the canonical 529-match workbook.

## 1. PitchAPI payload revision audit

### Implementation
- Deployed `pitchapi-history-read` Edge Function V9.
- The history reader preserves all observed payload versions and selects the latest version only after exact-hash shot-level validation.
- For each revised match, the selected version must reproduce the match summary's home/away shot counts and home/away xG sums from shot rows carrying the exact selected `shot_payload_sha256`.
- Duplicate shot-key payload conflicts, unknown teams, invalid xG, missing exact-hash rows, count mismatches, or xG mismatches fail closed and remain quarantined.
- `merge_pitchapi_history.py` now carries the verified revision audit into the private aggregate report.
- Regression coverage was added for preserving verified revision evidence without re-quarantining the selected match.

### Live verification — GitHub Actions run 51940881153
- Status: SUCCESS.
- Historical matches read: 447.
- Revised match IDs: 26.
- Latest payload revisions independently verified: 26/26.
- Exact-hash shot rows checked across the 26 selected versions: 713.
- Home and away shot counts: exact match for all 26.
- Home and away xG sums: exact match for all 26.
- Unresolved payload conflicts: 0.
- History rows quarantined by the new reader: 0.
- Five older payload versions also retained exact-hash shot-detail coverage; older versions without shot detail remain documented as unauditable, not silently rewritten.
- Feature build: 401 upcoming cross-source-reconciled fixtures, 192 team-venue strength rows, 0 unresolved team IDs, 0 kickoff rejections, 0 feature rejections.
- Ten lock submissions were duplicates of existing records; zero new immutable locks were stored in this run.

### Lock safety remains separate
The six pre-existing forecast locks that reference revised match hashes remain quarantined. A direct query of `forecast_lock_integrity_audits` confirms six append-only QUARANTINED records with reason `FEATURE_HISTORY_CONTAINS_CONFLICTING_PITCHAPI_SNAPSHOT_HASHES`. They were not reactivated by V9 and require a separate lock-level historical audit.

The PitchAPI rights position is unchanged: internal research only pending written betting-integration and upstream-rights clarification. Of the 50 previously registered PitchAPI locks, 6 remain quarantined; the other 44 are not equivalent to 44 rights-cleared commercial locks (8 are internal-only and 36 still lack public-endpoint rights verification).

## 2. Bundesliga historical result reconciliation

### Implementation
- Added explicit deterministic ESPN name aliases for FC Cologne / 1. FC Köln, TSG Hoffenheim / TSG 1899 Hoffenheim, SV Elversberg / SV 07 Elversberg, Hamburg SV / Hamburger SV, and other documented club-name variants.
- No fuzzy matching was introduced.
- Added regression tests for the promoted-club aliases.

### Live verification — GitHub Actions run 51941195257
- Status: SUCCESS.
- OpenLigaDB finished results: 126.
- ESPN exact date/home/away/score matches: 126/126.
- Unresolved fixtures: 0.
- Score conflicts: 0.
- Results missing from the canonical workbook: 38.
- Rows appended to the temporary QA copy: 38.
- xG fields on supplemental result rows: NULL.
- Canonical workbook modified: false.
- Same-day match clusters remain intact.

The 126-result supplemented Bundesliga partition is feasible across three chronological windows without splitting match dates: **43 / 39 / 44** matches, each above the minimum of 20.

ESPN remains a QA cross-check only and is not a model input. OpenLigaDB remains the score source under ODbL-1.0 attribution/share-alike terms.

## 3. Historical Form and xG/Harman research QA

The same successful audit run completed the isolated historical QA tracks:

### OpenFootball Form-history QA
- 927 prior-season result rows appended to a temporary QA copy.
- Prior rows have NULL xG and are not evaluation targets.
- Three current-season chronological windows meet the Form minimums.
- Canonical workbook modified: false.

### XGMind static 2025/26 prior-only QA
- 1,750 historical rows appended to an isolated QA copy.
- Current-season XGMind xG was cleared from that copy and not used.
- Overall evaluated samples: Form 528; xG 411; Harman50 411.
- All three chronological windows meet the per-league minimum for Form, xG and Harman50.
- Window 1 xG/Harman50 counts (PL, La Liga, Bundesliga, Serie A, Ligue 1): 30, 34, 32, 32, 28.
- Window 2: 23, 25, 27, 25, 23.
- Window 3: 24, 30, 28, 25, 25.
- Static-prior release gate: historical window coverage passed; decision remains HOLD because prospective immutable locks are not established and upstream rights provenance remains unresolved.

### XGMind rolling 30-day lagged QA
- Still fails historical window coverage for xG/Harman50 in the first window.
- XGMind does not provide record-level captured-at timestamps in the audited archive; the 30-day rule is a conservative publication-delay proxy, not proof of point-in-time availability.
- Rows without an independent score cross-check remain quarantined.
- No current-season XGMind xG is promoted into production features.

## 4. Integrity and rights safeguards retained
- The 529-match canonical workbook remains unchanged.
- No model coefficients were modified.
- PitchAPI, XGMind, 11footy, OpenFootball and other xG tracks remain separate.
- Historical prediction records remain append-only.
- Raw provider payloads and forecast values were not published to the public repository.
- OpenLigaDB supplemental scores remain in QA only; xG is NULL.
- No model is promoted for betting or commercial use.

## 5. Remaining Phase 1 acceptance gates

1. Complete a separate historical audit of the six quarantined forecast locks; do not reactivate them automatically.
2. Resolve XGMind's upstream-provider provenance and establish record-level point-in-time evidence or keep it excluded from production locks.
3. Complete written PitchAPI betting-integration and upstream-rights clarification; keep the provider internal-only until then.
4. Complete independent injury/availability and confirmed-lineup source coverage across all five leagues.
5. Reach at least 100 new, real, rights-cleared prospective immutable locks across the five leagues, with timestamps, canonical match IDs, model versions and SHA-256 manifests. Existing duplicate submissions and quarantined locks do not count.
6. Complete the remaining independent walk-forward and calibration review; do not alter coefficients without separate tests.

**Final status: HOLD.** The two repairs in this update close the PitchAPI latest-payload hash conflict and Bundesliga ESPN alias-reconciliation gaps. They do not satisfy the prospective-lock, rights-clearance, lineup/injury, or full Phase 1 acceptance criteria.
