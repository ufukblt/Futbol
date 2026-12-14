# PHASE 1 — OpenPlay release access diagnosis V152
Date: 2026-12-14

## Decision
OpenPlay remains a **documented candidate, not an ingested or verified dataset**. Do not count it toward the Phase 1 data-ingestion gates. Do not route it into training, backtests, model features, or Supabase until the official release files can be retrieved and their published checksums verified.

## What was tested
GitHub Actions run: https://github.com/ufukblt/Futbol/actions/runs/49331603249
Job log: https://github.com/ufukblt/Futbol/actions/runs/49331603249
The run completed successfully because the audit is designed to record provider failures and continue with the independent Football Charts coverage check. A successful workflow conclusion does **not** mean OpenPlay downloaded successfully.

The runner's unauthenticated endpoint diagnosis recorded:
- GitHub release API: HTTP 403, GitHub API rate limit exceeded for the runner IP.
- Release HTML page for `data-v0.1.0`: HTTP 404.
- Direct `checksums.json` release asset: HTTP 404.
- Direct `SHA256SUMS.txt` release asset: HTTP 404.
- Raw `README.md` at the `data-v0.1.0` tag: HTTP 404.
- The official Python package `openplay==0.1.0` installed successfully, but its supported fetch path failed with HTTP 404 while attempting to retrieve the release checksum manifest.

The current indexed upstream README/release documentation still describes the v0.1.0 release, its CC BY 4.0 attribution, and the advertised five-league coverage. Those indexed descriptions are not a substitute for downloadable bytes, a verified checksum, or a current live endpoint response.

## Important distinction
The 403 on the API endpoint is rate limiting; it does not establish that the release is absent. The independent 404 responses from the release page, direct asset URLs, and raw tag path show that the expected public tag/asset route was not reachable from the runner at test time. The exact upstream cause is not proven (for example, tag/asset removal, visibility change, URL change, or edge behavior).

No repository token was forwarded to the independent OpenPlay repository. No credentials were exposed to a third party. No raw OpenPlay data was downloaded, committed, or ingested. Supabase `openplay_historical_match_xg` remains at zero rows according to the prior verified audit.

## Independent alternative checked
Football Charts' public `coverage.csv` downloaded successfully in the same audit (949 rows; 64,844 bytes; SHA-256 `594c9810ca33bf525918d18e24df119904e7c6683c0e74568bc11cd7af06685c`). It establishes current-season five-league coverage counts only. Match-level xG is paid-plan data; this CSV is not match-level xG and is not an OpenPlay replacement.

## Next permitted action
Resume OpenPlay only after the publisher restores the release/asset URLs or provides a verified alternate download host and checksum manifest. If that happens, fetch through the official reader or a publisher-approved route, verify every file SHA-256, audit coverage/gaps/duplicates, and only then consider ingestion. Until then, keep OpenPlay quarantined as `BLOCKED_ACCESS`.

## Phase 1 impact
- OpenPlay historical shot-xG ingestion: **BLOCKED**.
- OpenPlay file checksum verification: **NOT COMPLETED**.
- OpenPlay model-input approval: **NOT APPROVED**.
- Football Charts current-season coverage evidence: **VERIFIED, coverage-only**.
- Phase 1 remains open; Phase 2 remains closed.
