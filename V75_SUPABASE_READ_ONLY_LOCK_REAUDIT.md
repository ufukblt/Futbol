# V75 Supabase Read-Only Forecast Lock Re-Audit
Date: 2027-01-02 (Europe/Istanbul, UTC+3)
Project: lkxrcrwvcloqdlwyvbdv
Operation: SELECT-only. No INSERT, UPDATE, DELETE, DDL or RPC executed.

## Current lock inventory
A fresh grouped SELECT against public.football_forecast_locks returned 504 rows:
- Bundesliga 90
- La Liga 103
- Ligue 1 48
- Premier League 148
- Serie A 115

All 504 have input_cutoff_utc, created_at_utc and locked_at_utc before kickoff_utc. All 504 have a 64-character record_sha256 field. Only 75 have both home_team_id and away_team_id (Bundesliga 9, La Liga 14, Ligue 1 1, Premier League 37, Serie A 14). Timestamp ordering and presence of a hash field do not independently prove hash bytes are correct or inputs' rights/PIT eligibility.

## Rights-audit inventory
The rights-audit table has multiple evidence rows per forecast, so raw audit-row totals must not be summed as unique locks:
- openfootball_results / CLEARED_CC0 / commercial_use_permitted=true: 39 unique locks (10 Premier League, 10 La Liga, 9 Bundesliga, 10 Serie A, 0 Ligue 1).
- strikerapi_list_games / CLEARED_STRIKERAPI: 39 unique locks, but StrikerAPI is paid and excluded under the free-only rule.
- open-matchday / NON_COMMERCIAL: 390 unique locks, commercial_use_permitted=false; excluded.
- ESPN / UNVERIFIED_PUBLIC_ENDPOINT: 390 unique locks; excluded pending rights evidence.
- canonical_workbook / USER_SUPPLIED_RIGHTS_UNVERIFIED: 390 unique locks; excluded pending row-level provenance.
- fixture_reconciliation / DERIVED_FROM_UNCLEARED_SOURCES: 399 unique locks; excluded.
- PitchAPI / PITCHAPI_INTERNAL_ONLY: 9 unique locks in the rights audit, commercial_use_permitted=false; excluded.
- Additional PitchAPI-related unverified public endpoint evidence rows exist for 66 locks; excluded pending source-rights review.

The openfootball_results 39 locks are not sufficient for Phase 1 acceptance: fewer than 20 in each league, no Ligue 1 locks, and no corresponding integrity-audit rows were found for those 39 locks in forecast_lock_integrity_audits. They remain a rights-cleared subset, not an accepted verified lock cohort.

## Integrity audit
A SELECT grouped by integrity_status returned 6 QUARANTINED audit rows. No PASS/VERIFIED integrity status rows were present. This does not establish a complete integrity audit for all 504 locks.

## Phase 1 conclusion
- Total existing locks: 504.
- Locks with pre-kickoff lock/cutoff/creation timestamps: 504.
- Rights-cleared CC0 source locks (OpenFootball): 39.
- Free-only eligible, integrity-verified Phase 1 locks established by this query: 0.
- League minimum 20: not met in any league from the OpenFootball rights-cleared subset.
- Phase 1: HOLD.

No new lock was created, modified, backfilled or deleted. The 529-match historical archive was not touched.
