# PHASE 1 — OpenFootballBase retrieval execution result (V100)
Date: 2026-12-14

## Objective
Continue the ordered Phase 1 historical-roster verification by retrieving the pinned OpenFootballBase-Data release and checking its archive digest before inspecting its Parquet contents.

## Release metadata re-check
Repository: https://github.com/florentfougeres/OpenFootballBase-Data
Tag: data-1.46.5
Release: https://github.com/florentfougeres/OpenFootballBase-Data/releases/tag/data-1.46.5
Asset: openfootballbase-data.tar.gz
Published size: 59,837,607 bytes
GitHub asset digest: sha256:e4a287f39514aea41538f2e061189425613f2b923ad55b85bc1ff63929c82273

The release API metadata confirms the asset exists and exposes its digest. This is a publisher-provided digest, not an independently computed digest.

## Retrieval attempt
- Attempted to download the exact browser_download_url to the execution container.
- The runtime failed DNS resolution (Temporary failure in name resolution).
- Attempted GitHub API asset endpoint as an alternate route; the container download utility requires the URL to be opened by web first, and the binary endpoint was not accessible as a readable web page.
- GitHub connector fetch is text-only and cannot return binary release assets.
- Therefore: no local archive, no independent SHA-256 computation, no manifest inspection, no Parquet row extraction. Do not mark the retrieval or verification as complete.

## Safe next execution path
Run the retrieval inside GitHub Actions (where GitHub release endpoints are reachable), not on the user's phone and not via public repository storage:
1. Manual-only workflow with pinned tag data-1.46.5 and exact asset name.
2. Read GitHub release metadata via API and require asset id/name/size/digest to match the pinned values above.
3. Download the asset in the runner; compute sha256sum and compare to the expected digest before extraction.
4. Extract into a temporary runner directory only; parse manifest.json and verify every listed file's SHA-256.
5. Query only the five target league codes and seasons; export club_season rows with season, competition, club, source_title, source_revid, players, known_gap_reason.
6. Retain the resulting verification artifact privately with its own SHA-256; never publish raw archives or user workbook in the public repository.
7. Keep all rows UNVERIFIED until independently corroborated against official historical league sources. No fuzzy team-name auto-approval.

No workflow was dispatched or data ingested in this execution. Do not claim a successful download.

## Phase 1 status
HOLD. No changes to XGMind raw records, candidate-clean view, model coefficients, workbook, forecasts, or forecast locks.
Remaining blockers include independent historical roster confirmation, upstream rights review, OpenPlay asset retrieval, PitchAPI pre-kickoff xG, private workbook storage, 100 prospective locks (20 per league), and three chronological walk-forward windows per league with calibration metrics.
