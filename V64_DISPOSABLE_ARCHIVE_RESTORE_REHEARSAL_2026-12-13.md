# V64 — Disposable 529-match archive backup/restore rehearsal

**Date:** 2026-12-13  
**Result:** PASS — disposable mirror only; NOT a persistent V64 production database.

## Scope and source

- Read the canonical Library workbook `2026_27_Futbol_Model_Merkezi_v11_ZAMAN_DUYARLI_TAKIM_GUCU.xlsx` in read-only mode.
- Source workbook SHA-256: `20d12d701f64a0117461baedb4227410a090c152de518a07169cceed56e936d2`.
- Used its `Mac_Duzeyi` sheet: 529 match rows, all 529 with non-null home and away xG.
- Created a disposable SQLite mirror in a temporary directory, with 5 leagues, 120 teams, 529 matches, 529 xG observations and one source-snapshot manifest row. Source license is recorded as UNKNOWN and the permitted-use note explicitly limits the mirror to private QA/restore rehearsal.
- No database, raw workbook, provider response or historical forecast was committed to GitHub or the Library.

## Backup and restore steps

1. Created the disposable SQLite source database from the 529 archived match/xG rows.
2. Ran `PRAGMA integrity_check` and `PRAGMA foreign_key_check` before backup.
3. Used SQLite's online backup API to write a separate backup file.
4. Calculated SHA-256 for the backup.
5. Restored to a new destination path only after validating the expected SHA-256.
6. Re-ran integrity and foreign-key checks; compared table counts and aggregate home/away xG sums.
7. Supplied a wrong SHA-256 to a second restore attempt; the operation was rejected before the destination file was created.

## Results

| Check | Before | After restore |
|---|---:|---:|
| Leagues | 5 | 5 |
| Teams | 120 | 120 |
| Matches | 529 | 529 |
| xG observations | 529 | 529 |
| Source snapshots | 1 | 1 |
| Home xG sum | 887.8985 | 887.8985 |
| Away xG sum | 737.5414 | 737.5414 |
| SQLite integrity | `ok` | `ok` |
| Foreign-key violations | 0 | 0 |

- Backup SHA-256: `9dde5fca34e0b7278720c6460c1185c706e5ac8a6c9f3bfd7024ec7501a4eee9`.
- Restored database SHA-256 exactly matched the backup SHA-256.
- Wrong-digest rejection: PASS; no restore destination was created.

## Limitations — do not overstate this test

- This was a disposable mirror schema containing the canonical 529 match/xG records. It was not the complete V64 eight-migration production schema, and it was not deployed to persistent owner-controlled storage.
- The snapshot capture timestamp records the local rehearsal import time, not historical provider publication time. No point-in-time availability claim is made.
- No scheduled backup, encryption-at-rest configuration, off-site copy, retention policy, recovery-point objective, recovery-time objective or production restore operator was configured.
- The full V64 migration and importer suites remain separately covered by GitHub Actions regression tests; this rehearsal complements those tests but does not replace them.

## Decision

**Backup/restore mechanism smoke rehearsal: PASS.**  
**Persistent production database and operational backup gate: OPEN / HOLD.**

Next: continue the chronological walk-forward and immutable pre-kickoff lock gates. No merge, Phase 2 or production promotion.