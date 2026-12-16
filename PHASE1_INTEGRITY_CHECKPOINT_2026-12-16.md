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
