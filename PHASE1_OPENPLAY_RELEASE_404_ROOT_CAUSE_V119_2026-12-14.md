# V119 — OpenPlay release retrieval root-cause audit

Date: 2026-12-14 UTC

## Confirmed facts

- The GitHub Actions audit run `49285055509` completed successfully as a workflow, but the OpenPlay data retrieval subtask was reported as `BLOCKED`.
- Runtime error: `HTTP Error 404: Not Found` on the first call to the package reader's `fetch("checksums.json")`.
- Installed package: `openplay==0.1.0`.
- The published package reader source `nlbair/openplay-py/src/openplay/_data.py` defines:
  - `DATA_REPO = "nlbair/openplay"` by default.
  - `DATA_TAG = "data-v0.1.0"` by default.
  - It requests `https://api.github.com/repos/{DATA_REPO}/releases/tags/{DATA_TAG}` to resolve release assets when a GitHub token is present.
  - It requests the direct GitHub release asset URL when no token is present.
- Direct GitHub API checks on 2026-12-14 returned HTTP 404 for:
  - `https://api.github.com/repos/nlbair/openplay`
  - `https://api.github.com/repos/nlbair/openplay/releases`
  - `https://api.github.com/repos/nlbair/openplay/releases/tags/data-v0.1.0`
- The separate package repository `nlbair/openplay-py` exists and has release `v0.1.0`, but that release contains no data assets. Its existence does not resolve the missing data repository.
- The package's documented dataset access path therefore points to a data repository/tag that is not publicly resolvable at the audited URL at this time.

## Root cause classification

This is not a Python syntax issue, package installation failure, or SHA-256 mismatch. The reader package installs, but its configured data-release origin is unavailable (404). The previous workflow's attempt to use the package reader cannot complete until the publisher restores the repository/release, changes the documented data origin, or supplies an alternate official asset location.

## Safe next action

1. Do not retry the same 404 endpoint repeatedly.
2. Request/verify the publisher's current official data repository and release URL; do not guess a renamed repository.
3. Once an authoritative URL is supplied or publicly verifiable, download the published checksum manifest and assets, verify each SHA-256, then inspect the five-league coverage and ingest only after schema and license checks.
4. Keep OpenPlay historical ingestion disabled and its Supabase table at zero rows until these checks pass.

## Phase 1 impact

- OpenPlay remains a research candidate based on published project descriptions, but it is **not an operationally verified source** in this project.
- No OpenPlay match/shot data has been imported, no release checksums have been verified, and no OpenPlay xG may enter model training or predictions.
- The Football Charts V118 coverage audit is independent and remains valid; its result does not depend on OpenPlay.

## Evidence

- Package reader source: https://github.com/nlbair/openplay-py/blob/main/src/openplay/_data.py
- Package docs and release: https://pypi.org/project/openplay/0.1.0/
- Package repository release: https://github.com/nlbair/openplay-py/releases/tag/v0.1.0
- Expected data release URL from package defaults: https://github.com/nlbair/openplay/releases/tag/data-v0.1.0
