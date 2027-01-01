# V67 — PitchAPI cohort reconciliation

**Status: PARTIALLY_FIXED / UNVERIFIED**  
Audit date: 2027-01-01 (Europe/Istanbul)

## Current counts
- Match xG: 394 rows, one distinct ingestion run (run 10), 394 unique provider match IDs.
- Lineup snapshots: 587 rows across many ingestion runs; current run-level query shows runs 14–93, with the newest run 93 containing 23 rows.
- Previously audited match snapshots: 1,588 rows / 467 matches.
- Previously audited shot snapshots: 23,142 rows / 370 matches.
- Quarantine: 26 rows.

## What is now established
The 587 lineup rows are not one cohort. They were accumulated across numerous ingestion runs between 2026-12-14 and 2027-01-01. This explains why a historic report of 403 rows / 53 matches need not match the present cumulative table. It does not, by itself, identify the exact 184 additional rows or establish which cohort was used in the earlier report.

Match xG rows are all in ingestion run 10, captured 2026-12-13 17:33–17:37 UTC (20:33–20:37 Istanbul). The match-xG table's 394-row cohort is therefore distinct from the later accumulating lineup cohorts.

## Unresolved
- Exact 447 / 26 revised match / 713 selected shots / 775-of-775 hash cohorts were not reconstructed from raw immutable IDs in this pass.
- Full run-level grouping of match and shot snapshot tables still required.
- Raw payload hash recomputation not completed.
- Canonical match ID join coverage and duplicate snapshot semantics need a complete per-run ledger.
- The six forecast integrity quarantines remain quarantined. No records were reactivated.
- PitchAPI upstream rights and betting-model rights remain uncleared; internal research only.

## Safety
No Supabase rows were changed. Do not deduplicate snapshots or use PitchAPI in production until provenance and rights are independently cleared.