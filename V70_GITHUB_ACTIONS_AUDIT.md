# V70 GitHub Actions Audit
Date: 2027-01-02 Europe/Istanbul
Status: PARTIALLY VERIFIED

## Repository
Default branch is `main`; current main head `f33b2b02d3d53e9b03b2d2f066b67272ad8cdfa3`. Branch API reports branch protection disabled. Repository rulesets were not conclusively inspected.

## BSD workflows
Workflow metadata:
- Historical probe ID 469734706, state active.
- Five-league probe ID 469730222, state active.

V69 branch definitions were fetched and both declare `workflow_dispatch`. Both read `secrets.BSD_API_KEY`; raw provider payloads are runner-local and the intended retained artifact is a sanitized summary.

## Important inconsistency
Contents API requests for both workflow paths on main returned 404. Workflow metadata nevertheless resolves both workflow pages and reports the file HTML URL under main. Treat default-branch file presence as UNVERIFIED pending Git tree-level confirmation. Do not copy files to main or alter workflow configuration based on a single endpoint result.

## Workflow logic risks
- Missing BSD_API_KEY writes a message and exits 0. This can yield a green job despite no provider request. It is not a successful data test. A future correction should explicitly mark the run as skipped/blocked or fail with a clear non-secret diagnostic.
- Artifact upload uses `if-no-files-found: ignore`; missing output may not fail the workflow. A green workflow without a summary must not be accepted.
- The collector is capped at 15 events / max 3 per league, so it is a bounded probe, not full-season validation.
- Workflow timestamps/inputs are described as UTC; user-facing reporting must convert to Istanbul.

## Dispatch
The connected GitHub toolset available during this audit has no workflow_dispatch operation. No workflow run was dispatched. Do not claim otherwise.
