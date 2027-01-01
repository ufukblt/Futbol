# V75 Phase 1 Gap Closure
Date: 2027-01-02 (Europe/Istanbul, UTC+3)
Status: HOLD

## OpenPlay
- Intended data repo/tag identified from public client source; API lookup remains HTTP 404.
- Raw dataset files unavailable; raw data tests and dataset SHA-256 remain UNVERIFIED.
- Upstream rights unresolved; PIT unverified.
- Eligible OpenPlay locks: 0.

## Open-Matchday
Pinned upstream ref 50636d7ac71b48885728c395d62ecc861f0c5164. Five league result files parsed independently:
- 764 rows; no duplicate (date, home, away) keys.
- No missing date/home/away, invalid scores or full-time result mismatches.
- Paired xG available for only 36/764 rows (4.71%); Ligue 1 0/126.
- 58 odds rows had update_utc earlier than kickoff_utc, but all used one common timestamp and timestamp semantics are not established.
- Dataset use is non-commercial only; excluded from the betting model.

## Supabase SELECT-only lock re-audit
- 504 locks total: PL 148, La Liga 103, Bundesliga 90, Serie A 115, Ligue 1 48.
- 504/504 cutoff, created and locked timestamps precede kickoff.
- 504/504 have a 64-character record_sha256 field; bytes were not independently rehashed.
- 75/504 have both team IDs.
- 39 OpenFootball CC0 rights-cleared locks across four leagues; none in Ligue 1. These 39 lack integrity-audit rows.
- 39 StrikerAPI rights-cleared locks excluded as paid.
- 390 Open-Matchday locks excluded as non-commercial.
- Integrity audit query returned 6 QUARANTINED rows and no PASS/VERIFIED status rows.
- Eligible, free-only, integrity-verified Phase 1 locks established by this re-audit: 0.

## Protected assets and operations
No Supabase write. No model coefficient changes. No model pipeline mixing. No archive or lock mutation. No raw provider payload committed. No main write and no PR #62/#64 merge.

## Remaining work
Recover OpenPlay data and rights evidence; establish source-level timestamp semantics and upstream permissions; obtain 100 genuine rights-cleared, integrity-verified pre-match locks with 20 per league; re-audit historical validation and source snapshots.
