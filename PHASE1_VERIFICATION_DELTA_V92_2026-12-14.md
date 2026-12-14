# Phase 1 verification delta — V92
Date: 2026-12-14

## Regression status
GitHub Actions run 49244513868 (commit 50ecac57d09b3b2fdfb883505b9590d030c68d86):
- Python provider collector regression tests: SUCCESS.
- Supabase integration script compilation: SUCCESS.
- The job's test and compile steps completed successfully; post-job cleanup was still running at last inspection.

## OpenPlay retrieval outcome
Two real GitHub Actions runs failed at the asset retrieval stage:
- 49243876009: GitHub Releases API metadata endpoint HTTP 404.
- 49243957430: direct checksums.json asset URL HTTP 404.
No assets were downloaded and no rows were ingested. The OpenPlay import workflow was returned to manual-only to stop automatic repeated failures. Supabase registry now records BLOCKED_UPSTREAM_ASSET_404.

## Remaining blockers unchanged
- Canonical workbook is present in ChatGPT Library and its local SHA-256 matches the expected value, but private-model-vault remains empty. Current connected Supabase actions do not expose Storage object upload, so a Dashboard upload or an upload-capable connector is required.
- OpenPlay needs a reachable verified mirror or maintainer-supplied assets and upstream-rights clarification.
- 529-row cross-provider reconciliation still needs explicit source-specific team aliases and a controlled import/transfer path; no fuzzy matching is allowed.
- PitchAPI historical xG snapshots are post-kickoff only; no historical pre-match point-in-time capture is proven.
- Only 9 genuine lock records exist, versus 100 required (at least 20 per league).
- daily-free-snapshot workflow runs triggered on recent pushes continue to conclude failure with zero reported jobs; exact cause is not yet evidenced. Do not call the daily pipeline healthy.

Phase 1 remains HOLD. No model coefficients or existing locks were changed.