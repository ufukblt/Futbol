# Phase 1 Verification Update V172 — 2026-12-26

## Executive decision

**Phase 1 remains HOLD. Phase 2 is not authorized.**

This update records the XGMind transfer/provenance repair performed after V171. No model coefficients were changed, and the canonical 529-match workbook was not modified.

## 1. XGMind transfer pinned to immutable source content

### Source revision
- Repository: `ddzyx/xgmind-football-xg-dataset`
- File: `data/european_football_xg_matches.csv`
- Latest commit touching the file: `b6ad156148c85de04c3386cb3d56dd2f5df867e7`
- Commit timestamp: `2026-12-25T20:30:47Z` (2026-12-25 23:30:47 Europe/Istanbul)
- Git blob SHA-1: `1788f3a0228d19d170f95da0662015252ea8370f`
- Raw file SHA-256: `d268030ebc10052e53eb3ea5ea970e78c35081df7437635df6b011610acf9734`
- GitHub reports the commit as unsigned (`verification.verified=false)); content identity is nevertheless checked by independently computing the Git blob SHA-1 and raw-file SHA-256.

### Ingestion changes
- `xgmind_public_archive_ingest.py` now resolves the latest commit touching the CSV, downloads the raw file from the immutable commit URL, computes the raw SHA-256 and Git blob SHA-1, and compares the computed blob hash with GitHub's file metadata before sending any rows.
- Supabase Edge Function `xgmind-public-archive-ingest` V4 validates both 40-character Git identifiers and the 64-character snapshot SHA-256.
- After upsert, V4 fills `source_git_blob_sha` only where it is NULL and only for rows carrying the exact current `source_snapshot_sha256`. Existing non-null blob identifiers are not overwritten.
- An initial trial failed closed on a Git blob framing mismatch before data upload. The Git blob NUL-byte framing was corrected; the subsequent run succeeded.

### Live verification — GitHub Actions run 51941786558
- Status: SUCCESS.
- Big Five rows read: 7,684.
- Complete home/away xG pairs: 7,684.
- Missing xG rows: 0.
- Upserted: 7,684.
- Source commit, blob SHA-1 and raw SHA-256 all recorded in the successful run output.

### Direct Supabase verification after transfer
| Check | Result |
|---|---:|
| Current-state rows | 7,684 |
| Unique provider match IDs | 7,684 |
| Append-only snapshot rows | 99,221 |
| Distinct source snapshot hashes | 13 |
| Rows in latest snapshot | 7,684 |
| Missing/invalid source snapshot SHA-256 | 0 |
| Missing/invalid match payload SHA-256 | 0 |
| Missing/invalid Git blob SHA-1 | 0 |
| Missing home/away xG | 0 |

Blob provenance is preserved in two cohorts:
- 7,601 original records retain their original Git blob SHA-1 `446d7b528979ed62e242e3930063b75e4ff23b89`.
- 83 newly added records now carry the latest Git blob SHA-1 `1788f3a0228d19d170f95da0662015252ea8370f`.

All 7,684 current-state rows have valid source snapshot, match payload and Git blob hashes. The 83 previously missing Git blob identifiers were filled without overwriting the 7,601 original identifiers.

Note: the existing `source_updated_at` field in the ingest schema records the snapshot observation/ingestion time, not the GitHub commit timestamp. The commit timestamp above is recorded separately in this audit. Neither timestamp supplies record-level historical point-in-time proof for earlier match kickoffs.

## 2. New foreign-competition contamination detected and quarantined

The latest archive revision added 35 rows whose competition label did not match the country:
- Bundesliga label / Austria: 6 rows.
- Premier League label / Ukraine: 7 rows.
- Serie A label / Brazil: 22 rows.

These 35 rows were appended to `xgmind_public_archive_quarantine` with reason `LEAGUE_COMPETITION_MISMATCH_KNOWN_FOREIGN_CLUB`. The original source rows were not deleted or rewritten.

Updated Supabase counts:
- Total source rows: 7,684.
- Total quarantined rows: 917 (882 prior + 35 new).
- Candidate-clean view: 6,767.
- Foreign league-country mismatches remaining in candidate-clean: 0.
- Valid-country 2026/27 rows in candidate-clean: 548.

The clean view is still a restricted research candidate, not a production-cleared data set.

## 3. Rights and point-in-time restrictions remain

- The dataset advertises CC BY 4.0, but GitHub's license API reports `license=null` and the repository has no root LICENSE file.
- The upstream xG data providers are not itemized. The chain of rights for commercial model training remains unverified.
- The GitHub source commit is unsigned.
- XGMind's stated 30-day publication delay is not record-level captured-at evidence. The static 2025/26 prior-only QA passed three retrospective windows, but it is not prospective lock evidence.
- The rolling 30-day proxy remains insufficient for production approval; the first window still fails xG/Harman coverage and cannot establish record-level PIT availability.
- Keep XGMind separate from PitchAPI, 11footy, OpenFootball and all other xG providers.

## 4. Phase 1 status after V172

Completed in this update:
1. Latest XGMind source commit and raw file content are pinned by commit SHA, Git blob SHA-1 and SHA-256.
2. All 7,684 current-state records have valid source and payload hashes.
3. The 83 missing Git blob identifiers are repaired without overwriting original blob identifiers.
4. Thirty-five newly detected foreign-competition rows are quarantined.
5. Candidate-clean view now contains zero league-country mismatches.

Still open:
1. XGMind upstream provider provenance and commercial/model-training rights clearance.
2. Record-level point-in-time evidence; the 30-day lag is only a proxy.
3. Six PitchAPI forecast locks remain quarantined pending separate lock-level historical audit.
4. Independent confirmed-lineup, injury and availability sources across all five leagues.
5. At least 100 new, rights-cleared prospective immutable locks across five leagues. Existing duplicates and quarantined locks do not count.
6. Final independent walk-forward/calibration acceptance.

**Final status: HOLD.** This transfer repair closes the XGMind hash gap and refreshes the competition quarantine. It does not clear XGMind for production, betting or commercial model training and does not authorize Phase 2.
