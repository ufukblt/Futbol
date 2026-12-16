# Phase 1 shortcut decision — 2026-12-16

## Decision
Use a two-gate closure path. Do not rebuild the system, change model coefficients, weaken point-in-time rules, delete existing locks, or move Phase 2/3 forward.

- **Gate A (working core):** verify current fixture/result pipeline, existing lock integrity, private workbook retrieval/hash, and separate Form/xG/Harman tracks. Keep missing features explicitly UNKNOWN.
- **Gate B (full Phase 1 sign-off):** prospective outcome evaluation, per-league/date-cluster coverage, rights clearance, point-in-time xG, lineup/injury/odds evidence, and tested backup/restore.

Gate A can be delivered earlier without claiming Gate B is complete.

## Live database snapshot (read-only, 2026-12-16)
Tables: public.football_forecast_locks, public.football_forecast_audits.

| League | Rows | Distinct source_event_id | Distinct fixtures with lock lead <=48h |
|---|---:|---:|---:|
| Bundesliga | 73 | 73 | 1 |
| La Liga | 71 | 70 | 2 |
| Ligue 1 | 42 | 42 | 1 |
| Premier League | 103 | 102 | 2 |
| Serie A | 84 | 83 | 3 |
| **Total** | **373** | **370** | **9** |

All rows had non-null source snapshot and quality JSON, 64-character lowercase SHA-shaped record hashes, and the basic timestamp ordering (created/cutoff/locked before kickoff). This is a structural SQL check only; it does NOT recompute the canonical record hash or prove source payloads were available at the stated cutoff.

Three fixtures have two rows, one per model version:
- La Liga event 401882772
- Premier League event 401879205
- Serie A event 401874783

Count fixtures by `league + source_event_id`, not raw rows. Do not count multiple model tracks as multiple matches.

## Important interpretation
- 370 distinct pre-kickoff fixture identities exist in the current database snapshot.
- Only 9 have lock lead times of 48 hours or less.
- 361 were locked more than 48 hours before kickoff. They are not to be silently relabelled as 48-hour locks.
- Existing lock data must be preserved. Whether the 48-hour lead rule is mandatory for acceptance must be read from the approved policy/version; do not retrofit the rule or alter historic timestamps.
- The lock dates span 2026-12-13 through 2026-12-15. A raw count alone does not prove three valid chronological evaluation windows. Outcome audits and date-cluster partition rules still apply.
- The database row hash must be recomputed from the canonical lock payload outside SQL and compared with record_sha256 before a lock is accepted as integrity-verified.

## Fastest safe implementation order
1. Run the read-only integrity audit against all 373 rows: recompute record hashes using the exact canonical JSON routine used by forecast_locker.py; check immutable trigger/policy; check event identity, league, kickoff, cutoff, source snapshot IDs and model version.
2. Build a fixture-level ledger: one row per league/event ID, with independent Form, xG and Harman prediction tracks attached; duplicate model records are not duplicate fixtures.
3. Resolve the 48-hour policy explicitly from the existing approved code/report. Keep both counts: all valid pre-kickoff locks and <=48h subset.
4. Preserve existing records. Collect only missing eligible fixtures, with a balanced target of at least 20 distinct fixtures per league, and never manufacture records or change timestamps.
5. Reuse the already-passing OpenFootball 2025/26 historical Form validation; do not rerun it as evidence for xG or current-season workbook validation.
6. Complete private workbook fetch/hash verification using the existing GitHub OIDC -> Supabase Edge Function path. Keep the workbook in private storage and runner temporary storage only.
7. Keep source gaps as UNKNOWN. Do not block the Form-only working core on missing odds/injuries/lineups; do block any model track that requires those features.
8. After matches finish, append post-match audits and run the date-cluster, per-league metrics and bootstrap evaluation. No retrospective backfill may be represented as prospective performance.
9. Perform one restore test from the private backup and one complete scheduled hash-only snapshot run.

## Non-negotiable safeguards
- No deletion/rewriting of historical forecast locks or audits.
- No fabricated locks, results, lineups, injuries, odds or xG.
- No post-kickoff data in pre-kickoff features.
- No mixing PitchAPI, XGMind, 11footy, Understat or Sportmonks xG series.
- No coefficient change or model blending without prospective walk-forward evidence.
- No public GitHub commits of raw provider payloads or private workbook contents.

## Status
This file records a shortcut decision and read-only database audit. It does not declare Phase 1 complete. Gate A and Gate B remain subject to the verification steps above.
