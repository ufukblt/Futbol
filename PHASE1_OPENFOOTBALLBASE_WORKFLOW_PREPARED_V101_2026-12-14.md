# PHASE 1 — OpenFootballBase roster verification workflow prepared (V101)
Date: 2026-12-14

## Implemented
Added manual-only GitHub Actions workflow:
- File: .github/workflows/verify-openfootballbase-rosters.yml
- Commit: 2cb26cbbb5620969a9816b65bfae641248de536f
- Workflow name: Verify historical club-season roster source
- Trigger: workflow_dispatch only; no schedule, no push trigger.
- Permissions: contents: read.
- Pinned source: OpenFootballBase-Data data-1.46.5, release asset id 879097111.
- Requires publisher digest, asset id, size, and tag to match the V100 pinned values.
- Downloads archive in GitHub runner, independently computes SHA-256, checks size.
- Checks tar paths before extraction.
- Verifies manifest-listed file hashes.
- Uses DuckDB to extract only five target competition codes (ENG-PL, ESP-LL, DEU-BL, ITA-SA, FRA-L1) for seasons 2022/23 through 2026/27.
- Exports club_season fields including season, competition, club, source title, source revision, players, and known gap reason, plus coverage summary.
- Uploads only the derived verification extract and provenance/attribution files as a 14-day Actions artifact; does not upload the 60MB raw archive or any user workbook.
- Output remains UNVERIFIED pending independent official league cross-check.

## Important limitation
The connected GitHub tools expose repository/file operations and workflow-run inspection, but no workflow_dispatch invocation action. The workflow is committed and ready for manual execution from GitHub Actions; it has NOT been run. No successful download, local digest verification, manifest verification, Parquet extraction, or artifact creation is claimed.

## Security and data handling
- No secrets are required.
- No Supabase changes.
- No raw XGMind data changes.
- No model coefficients or forecast locks changed.
- Artifact retention is 14 days; this is temporary review output, not canonical long-term storage.
- Wikipedia-derived content remains subject to CC BY-SA 4.0 attribution/share-alike obligations; no production model training or redistribution approval is inferred.

## Next ordered steps
1. Execute this manual workflow in GitHub Actions and inspect run logs and artifact.
2. Validate extracted season/team counts against independent official league records.
3. Build exact, source-tagged historical crosswalk; uncertain rows remain UNKNOWN.
4. Continue remaining Phase 1 blockers: XGMind rights, OpenPlay asset 404, PitchAPI point-in-time xG, canonical workbook private storage, 100 prospective locks and 3 chronological windows per league.

## Decision
Phase 1 remains HOLD. No Phase 2/3 transition.
