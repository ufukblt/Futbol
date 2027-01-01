# V75 Implementation and Test Results
Date: 2027-01-02 (Europe/Istanbul, UTC+3)
Branch: v75/openplay-autonomous-gap-closure-20270102

## Completed
- Inspected V74 baseline and preserved its six reports.
- Identified OpenPlay's intended data repository/tag from public client code; data endpoint and tag remain 404.
- Confirmed the public OpenPlay Python package release has zero attached data assets.
- Added nine required V75 reports, plus Open-Matchday raw-data, odds/PIT and Supabase lock re-audit reports.
- Added scripts/audit_open_matchday.py: standard-library-only, pinned upstream commit, in-memory download, per-file retrieval timestamp in UTC/Istanbul, actual-byte SHA-256, CSV validation and JSON output. It does not save raw provider files.
- Independently parsed five pinned Open-Matchday results CSVs from upstream commit 50636d7ac71b48885728c395d62ecc861f0c5164: 764 rows, zero composite-key duplicates, zero missing date/home/away, zero invalid scores, zero full-time result mismatches; paired xG 36/764 (4.71%).
- Independently parsed five odds_fixtures files: 58 unique match IDs; update_utc preceded kickoff_utc in all 58. Timestamp semantics remain unverified because no upstream code explaining update_utc was found.
- Supabase read-only re-audit completed using SELECT statements only. No data writes were performed.
- Verified main branch SHA remains f33b2b02d3d53e9b03b2d2f066b67272ad8cdfa3 and protected=false.
- Verified PR #62 and PR #64 remain open; neither was merged.

## Actual checks performed
- CSV parsing and structural checks above executed in the connected audit runtime against pinned upstream GitHub file content.
- Supabase SELECT inventory: 504 forecast locks; all 504 cutoff/created/locked timestamps before kickoff; 39 OpenFootball CC0 rights-audit locks, none in Ligue 1; those 39 had no integrity-audit rows.
- Rights table: 390 Open-Matchday non-commercial locks excluded; 39 StrikerAPI locks excluded as paid; ESPN and derived-source rights remain unverified.
- Integrity audit table: 6 QUARANTINED audit rows; no PASS/VERIFIED rows returned.
- GitHub branch comparison confirms V75 is ahead of V74 by 14 commits and behind by 0.

## Not executed
- The committed Python script was not executed end-to-end in this environment.
- No local unit-test suite was run for the committed script.
- No raw Parquet data or OpenPlay release assets were retrieved.
- No OpenPlay data-file SHA-256 was computed.
- No upstream timestamp implementation was available for inspection.
- No workflow dispatch was performed.
- No Supabase write was attempted.

## Test outcome
- Open-Matchday structural CSV checks: PASS for the tested snapshot only.
- Open-Matchday xG coverage: FAIL for five-league xG model sufficiency.
- Open-Matchday rights/PIT for betting use: BLOCKED.
- OpenPlay raw data, hash and rights gates: BLOCKED/UNVERIFIED.
- Phase 1: HOLD.
