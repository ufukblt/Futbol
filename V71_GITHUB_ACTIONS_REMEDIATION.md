# V71 GitHub Actions Remediation
## Findings
- Main Contents API fetch returned 404 for both BSD workflow paths.
- V69 and V71 branch copies exist and include workflow_dispatch.
- No workflow dispatch tool is exposed by the connected GitHub integration; no run was started.
- Secret presence cannot be checked through GitHub metadata without exposing secret values; never attempt to reveal it.

## Changes on V71
Both workflows now:
1. Validate `BSD_API_KEY` and exit nonzero when missing.
2. Use `set -euo pipefail`.
3. Require a non-empty sanitized summary.
4. Upload artifact with `if-no-files-found: error`.
5. Keep raw provider payloads in runner temp and delete them in an always step.
6. Increase bounded sample from 15 to 60 matches total, max 12 per league.

## Test status
Static source review only. No YAML parser/CI run, no GitHub Actions run ID, no artifact ID. Therefore workflow execution is **UNVERIFIED**, not successful.

## Manual safe run
1. Open repository Settings → Secrets and variables → Actions.
2. Confirm a secret named `BSD_API_KEY` exists; do not paste it into chat or commit it.
3. Open Actions → BSD private five-league probe → Run workflow.
4. Select branch `v71/phase1-remaining-gaps-closure-20270102`.
5. Use a bounded date window and `finished` for historical QA, or `upcoming` for lineup status. Avoid repeated runs; respect provider limits.
6. Confirm run conclusion is success, inspect sanitized summary and download artifact. A missing secret, missing summary, incomplete league mapping, API error or absent artifact must remain a failure.
7. Do not publish raw payloads or artifacts containing private provider data.

The historical workflow can be run similarly, with bounded dates; it is capped at 60 events / 12 per league.
