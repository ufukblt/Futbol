# Phase 1 Integrity Checkpoint — 2026-12-16

## Lock-file SHA-256 recomputation

The daily workflow ran `verify_forecast_lock_hashes.py` against every JSON lock file tracked under `forecast_locks/`.

- Files checked: 390
- Recomputed hashes matching stored `record_sha256`: 390
- Failures: 0
- Decision: PASS

The verifier uses the same canonical serialization as `forecast_locker.py`: UTF-8 JSON, sorted keys, compact separators, ensure_ascii=False, with `record_sha256` excluded from the hashed object.

## Database/repository scope reconciliation

Read-only Supabase counts at this checkpoint:

- Database lock rows: 399
- Database distinct forecast IDs: 399
- Public repository lock JSON files: 390
- Database-only IDs: 9, all with the `pitchapi-free-` prefix
- Database IDs in the other five prefix groups: 390

The nine PitchAPI provider records are intentionally not present as public repository JSON files. They remain in the private database; this is a scope distinction, not a hash failure. The 390-file PASS must not be described as a recomputation of all 399 database records.

## Latest daily workflow

- Workflow run: 49888588520
- Result: success
- Lock hash audit: PASS (390/390)
- Form lock sync: submitted 26, created 0, duplicates 26. These were already stored by the preceding successful run; no duplicate rows were added.

## Private canonical workbook

Storage metadata confirms the canonical workbook object remains in the private `private-model-vault` bucket:

- Object: `Untitled folder/2026_27_Futbol_Model_Merkezi_v11_ZAMAN_DUYARLI_TAKIM_GUCU.xlsx`
- Size: 827,342 bytes
- Last modified: 2026-12-14T18:33:13Z
- Previously verified SHA-256: `20d12d701f64a0117461baedb4227410a090c152de518a07169cceed56e936d2`

Storage metadata is not a fresh byte-for-byte download/hash check, so the prior SHA remains the latest confirmed file hash until a new OIDC fetch log exposes the computed value.

## Remaining holds

- The 2026/27 canonical workbook validation has 385 historical rows, but Bundesliga has 61 matches on 20 distinct dates. Three non-split date-cluster windows of at least 20 matches per league cannot be formed from this sample.
- Historical PIT xG and provider rights are not cleared.
- Lineups, injury/suspension, bookmaker odds, referee/card coverage are not complete for all five leagues.
- Prospective locks, result audits and a tested backup/restore procedure remain ongoing acceptance gates.

No coefficients were changed. No historical lock or audit row was modified.


---

## Addendum — post-V164 verification (2026-12-16)

This addendum supersedes the earlier statements above about the private workbook's latest hash check and the prospective Form lock/result-audit counts. The original checkpoint values are retained as historical context.

### Historical Bundesliga/Form cohort

- OpenFootball 2014/15–2025/26: 60 pinned source files, 21,589 completed results across the five leagues.
- Exact expected completed-match counts passed for all 60/60 source files. Bundesliga: 12 seasons × 306 = 3,672 results.
- Three contiguous date-cluster windows passed for all five leagues; same-day fixtures were not split.
- This is retrospective Form-only validation. It does not validate xG/Harman or current-season point-in-time coverage.
- Report: `PHASE1_OPENFOOTBALL_MULTISEASON_FORM_VALIDATION_V163_2026-12-16.md`.

### Prospective Form-only locks and 48-hour policy

- Current DB lock rows: 399; distinct forecast IDs: 399; distinct fixtures across tracks: 396.
- Form-only: 390 distinct prospective fixtures. Per league: Bundesliga 72, La Liga 79, Ligue 1 47, Premier League 101, Serie A 91. The Form-only count gate (100 total and at least 20 per league) now passes.
- PitchAPI full-model: 9 separate records; 3 fixtures overlap with Form-only records.
- The 48-hour kickoff ceiling applies only to PitchAPI full-model ingestion. The Form-only path has no maximum kickoff lead time; it requires fresh source snapshots, recent lock submission, and strict cutoff/created/locked/kickoff ordering.
- All 390 Form-only DB rows passed timestamp order, 64-hex hash field, three-source-snapshot and Form-only scope checks. The 390 public lock files passed local SHA-256 recomputation 390/390.
- The 9 PitchAPI database-only records remain outside the public lock-file hash audit; historic hashes are not reconstructed from normalized DB timestamps.

### Private workbook delivery and Form outcome audits

- Daily run 49907230415 (attempt 2) successfully fetched the private canonical workbook through GitHub OIDC and verified the approved SHA-256 `20d12d701f64a0117461baedb4227410a090c152de518a07169cceed56e936d2`.
- The 7-day ESPN scoreboard lookback recovered three completed Form fixtures that a future-only scoreboard had missed.
- New OIDC-protected `form-forecast-audit-ingest` validated lock hashes, audit hashes, Form-only scope and timestamp order, then inserted 3 Form audits. Response: `received=3, inserted=3, duplicates=0`.
- Current audit DB: 8 rows / 8 distinct forecasts — 3 Form-only ESPN audits and 5 PitchAPI audits.
- The first insert attempt exposed a missing service-role sequence grant. It was fixed and recorded in migration `20261216212000_grant_form_audit_sequence_service_role.sql`. Sequence access remains denied to PUBLIC, anon and authenticated.
- Both lock and audit tables remain RLS-enabled and append-only; UPDATE/DELETE triggers reject mutation. No existing lock or audit row was modified.

### Remaining Phase 1 holds

- Only 3 Form-only post-match audits exist so far; prospective outcome evaluation still needs more completed matches and three chronological outcome windows.
- The current 2026/27 canonical workbook still has only 61 Bundesliga matches across 20 dates; it cannot form three non-split windows with at least 20 matches per window.
- Historical PIT xG and provider rights are not cleared; xG/Harman full-model lock population remains insufficient.
- Lineup, injury/suspension, bookmaker odds, referee/card coverage is not complete for all five leagues.
- A tested backup/restore procedure remains open.

Phase 1 remains OPEN / HOLD. Phase 2 remains closed. No coefficients or historical lock records were changed.
