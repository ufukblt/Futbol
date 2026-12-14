# PHASE 1 — OpenPlay access proof, workflow notification fix and next source audit V115
Date: 2026-12-14

## A. OpenPlay access failure: proven root cause
- Installed publisher's official Python reader `openplay==0.1.0` successfully in GitHub Actions.
- First retrieval failed at `fetch('checksums.json')`, before any dataset file was downloaded.
- The reader's source code shows two retrieval paths: without token it GETs `https://github.com/nlbair/openplay/releases/download/data-v0.1.0/checksums.json`; with token it GETs `https://api.github.com/repos/nlbair/openplay/releases/tags/data-v0.1.0` then the release asset API URL.
- Both unauthenticated direct-download path and authenticated GitHub API release lookup returned HTTP 404 in runner attempts. Authenticated attempt was confirmed in run 49283644656; `OPENPLAY_GITHUB_TOKEN` was present and failure was in `_asset_urls()` API request.
- This proves current configured release tag/repository endpoint is unavailable to the workflow. It does not prove the data has been deleted; the public release page/PyPI metadata still advertises the preview. Need maintainer-confirmed replacement repository/tag/asset URLs or an alternate authorized mirror.
- No parquet files were downloaded, no checksum verified, and no Supabase ingestion performed. OpenPlay remains HOLD.

## B. OpenPlay audit code
- Added `audit_openplay_release.py` and `.github/workflows/openplay-release-audit.yml` to use publisher-maintained Python reader and verify release SHA-256 values.
- Initial workflow failed at release discovery as described above. Revised script now records OpenPlay failure and continues with Football Charts no-key coverage page/CSV discovery, rather than stopping on first provider failure.
- A second run after the resilient revision was not yet confirmed; do not claim Football Charts CSV has been downloaded.

## C. False/empty daily workflow notification fix
- The daily pipeline had push path filters. Source-register/documentation commits were producing workflow entries with `total_count: 0` jobs and `conclusion: failure` (for example runs 49283053118, 49283513921 and 49283556369). No collector job ran in these instances.
- Changed `.github/workflows/daily-free-snapshot.yml` to remove the push trigger entirely. Kept `workflow_dispatch` and scheduled execution at 05:25, 11:25, 17:25 and 23:25 UTC.
- This specifically prevents documentation/source-register commits from creating empty failed daily workflow notifications. It does NOT prove that scheduled data collection failures are fixed; scheduled runs still need to be audited independently.

## D. Test state
- Python regression workflow run 49283558727 completed SUCCESS on commit 44f45bfe2444f36804d5b7c230682d58bddea87a.
- OpenPlay audit run 49283644656 completed FAILURE because release discovery returned HTTP 404 even with GitHub token; root cause recorded above.
- Daily pipeline was not executed by this workflow edit because push trigger has been removed; verify next scheduled/manual run.

## E. Next execution sequence
1. Continue independent Football Charts coverage CSV retrieval and extract season-by-season counts for PL, La Liga, Bundesliga, Serie A and Ligue 1.
2. Request/locate corrected OpenPlay release asset endpoint; keep all downloaded files out of public GitHub.
3. Inspect free Sports Data Vault sample, validate schema and timestamps; no purchase until rights and model-training permissions are clarified.
4. Validate StrikerAPI capture timestamps and API responses; no key is assumed available.
5. Audit daily workflow next scheduled/manual execution and eliminate actual job failures only after inspecting their logs.
6. Preserve source independence and Phase 1 gate: 100 genuine prospective locks (minimum 20 per league) and three chronological walk-forward windows per league remain mandatory.