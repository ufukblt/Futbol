# PHASE 1 — PRIVATE MODEL UPLOAD RECOVERY V162
Date: 2026-12-14 (UTC)

## Verified upload
- Supabase project: `lkxrcrwvcloqdlwyvbdv`
- Private bucket: `private-model-vault`
- Object recorded by Storage: `Untitled folder/2026_27_Futbol_Model_Merkezi_v11_ZAMAN_DUYARLI_TAKIM_GUCU.xlsx`
- Storage metadata size: 827,342 bytes
- Storage metadata HTTP status: 200
- Local uploaded attachment size: 827,342 bytes
- Local SHA-256: `20d12d701f64a0117461baedb4227410a090c152de518a07169cceed56e936d2`
- Expected canonical SHA-256: same value; local file hash matches exactly.

## Root cause and fix
The existing `private-model-fetch` Edge Function version 3 expected the object at `canonical/2026_27_Futbol_Model_Merkezi_v11_ZAMAN_DUYARLI_TAKIM_GUCU.xlsx`, but the actual upload was placed under `Untitled folder/`. This path mismatch would have caused the scheduled runner to report the workbook missing.

Deployed Edge Function version 4. It now reads the exact uploaded object path. The private bucket, GitHub OIDC signature validation, repository/ref/workflow restrictions, expected byte count, and SHA-256 enforcement remain enabled. No public access was granted and no workbook was copied to GitHub.

## Remaining verification
- Supabase Storage object is present and size matches.
- Local SHA-256 matches the canonical expected hash.
- Runner-side download and remote-object SHA-256 have NOT yet been observed. The next scheduled `daily-free-snapshot.yml` run must complete the authenticated fetch and hash check.
- The workflow schedule is 05:25, 11:25, 17:25, and 23:25 UTC.
- No workflow-dispatch action is available in the connected GitHub toolset during this session; therefore no manual run is claimed.

## Phase 1 remains OPEN / HOLD
Current immutable forecast locks: 9/100.
- Bundesliga: 1
- La Liga: 2
- Ligue 1: 1
- Premier League: 2
- Serie A: 3

No backdated or synthetic locks were created. Three chronological evaluation windows and outcome-based per-league metrics remain gated on sufficient prospective locks and completed fixtures. Phase 2 remains closed.
