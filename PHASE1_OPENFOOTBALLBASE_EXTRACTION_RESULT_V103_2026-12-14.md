# PHASE 1 — OpenFootballBase extraction result (V103)
Date: 2026-12-14

## Execution
- Workflow: Verify historical club-season roster source
- Run ID: 49279715373 (run #3)
- Commit: ad964cd0e56bbd80ae8e57800266b39b78e83ef8
- Result: SUCCESS
- Job ID: 151619069193
- Artifact ID: 16748561919
- Artifact name: openfootballbase-club-season-crosscheck-data-1.46.5
- Artifact SHA-256: 7078e362c2d62d8e6d261b51493930f30d6e5b69ae29769463019f16d7a135f0
- Artifact expires: 2026-12-28T11:51:24Z
- Release archive digest: e4a287f39514aea41538f2e061189425613f2b923ad55b85bc1ff63929c82273
- Manifest-listed files independently hashed: 111

## Extracted dataset audit
- CSV rows: 482
- Unique (season, competition, club) keys: 482
- Duplicate keys: 0
- Competition totals: Bundesliga 90; Premier League 100; La Liga 100; Ligue 1 92; Serie A 100.
- Season totals: 2022/23 98; 2023/24 96; 2024/25 96; 2025/26 96; 2026/27 96.
- All 25 expected league-season groups present.
- Club counts match configured expected totals for all 25 groups.
- 480/482 rows have a linked club-season squad source title and revision.
- Missing squad source page/revision: Holstein Kiel and VfL Bochum, Bundesliga 2024/25. These are NOT missing membership rows; retain membership, flag squad-page provenance missing.

## Interpretation
Status: STRUCTURAL_COUNTS_PASS_NOT_OFFICIALLY_VERIFIED.
The successful workflow proves the pinned archive was downloaded, publisher digest matched, 111 manifest-listed files were verified, the export ran, and the extracted membership keys/counts meet the configured expected group sizes.
It does NOT prove that all rows are historically accurate or officially certified. The publisher documents Wikipedia/Wikidata-based inputs and CC BY-SA 4.0 / CC0. Keep the extracted crosswalk separate from model inputs; do not infer player availability, matchday lineups, or pre-kickoff xG from this source.
Official historical league-source corroboration remains mandatory before any row is promoted to VERIFIED.

## Next steps
1. Cross-check all 482 exact membership rows against official league season records; record source URL and capture timestamp per league-season.
2. Resolve the two missing squad-page provenance rows independently; do not delete the clubs from membership.
3. Preserve CC BY-SA attribution and share-alike obligations for derived extracts.
4. Continue Phase 1 blockers: XGMind provenance/rights, OpenPlay asset access, PitchAPI pre-kickoff capture, private canonical workbook storage, 100 prospective immutable locks, and 3 walk-forward windows per league.

## Gate
Phase 1 remains HOLD. No Phase 2/3 transition.
