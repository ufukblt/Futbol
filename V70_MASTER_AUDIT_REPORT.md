# V70 Master Audit Report
Audit date: 2027-01-02 (Europe/Istanbul, UTC+3)
Branch: `v70/phase1-final-technical-audit-20270102`
Base: V69 commit `04efe9b5f6dce44a597edf42e1e6ec22a54d10b3`
Status: **PHASE 1 HOLD**

## Executive decision
No production source promotion and no Phase 2 transition. This V70 branch records a fresh, read-only audit and reconciles known facts. It does not claim full acceptance.

## Verified repository facts
- Repository: `ufukblt/Futbol`, public, default branch `main`.
- Authenticated GitHub connection reports admin/push access.
- `main` head at audit: `f33b2b02d3d53e9b03b2d2f066b67272ad8cdfa3`.
- `main` branch API reports `protected=false`, protection disabled. No ruleset evidence was obtained; do not infer that no organization/repository rules exist.
- V65, V66, V67, V68 and V69 branches exist. V69 head: `04efe9b5f6dce44a597edf42e1e6ec22a54d10b3`.
- V68 to V69 comparison: one commit, one added report only; no code or workflow changes in that delta.
- V69 report exists and states HOLD/no production source promotion.

## GitHub Actions finding — important correction
GitHub's workflow metadata endpoints return active workflow records for:
- `bsd-historical-shotmap-probe.yml` (workflow ID 469734706)
- `bsd-private-five-league-probe.yml` (workflow ID 469730222)

Both workflow definitions were successfully read from V69 and contain `workflow_dispatch`. However, the repository Contents API returned 404 when the same paths were requested on `main`, while workflow metadata presents `main` as the HTML file location. This is conflicting evidence. Therefore the exact default-branch file state is **UNVERIFIED**, not "definitely absent" and not "definitely present". Do not change main based on this conflict. A direct Git tree/contents verification or GitHub UI confirmation is required.

The workflows are active in GitHub metadata. This does not prove that a particular account/session can see or invoke the Run workflow control, nor that the BSD secret exists. The GitHub connector exposed no workflow-dispatch action in this audit. No run was started by this audit.

## Live Supabase facts (read-only SELECT)
Project `lkxrcrwvcloqdlwyvbdv` is ACTIVE_HEALTHY, PostgreSQL 17.
- Forecast locks: 504.
- Forecast model versions: 390 Form V1; 39 Form V2; 75 PitchAPI combined.
- Lock timing: 504/504 input cutoffs before kickoff; 504/504 lock timestamps before kickoff; 504/504 created_at before kickoff.
- Rights audit rows: 2,088 across 504 distinct forecast IDs. Audit-row count is not unique eligible-lock count.
- XGMind match rows: 7,756; quarantine: 918; manifests: 19.
- PitchAPI: match_xg 394; match snapshots 1,588; shot snapshots 23,142; lineup snapshots **659**; ingestion runs 95.
- Latest lineup runs: run 93 = 23 rows; run 94 = 35 rows; run 95 = 37 rows. Runs 94 and 95 are new relative to earlier 587-row reporting.
- Run 95 completed 2027-01-02 00:52:21 Istanbul; 37 submitted/inserted lineups, zero rejected. Run 94 completed 2027-01-01 20:44:21 Istanbul; 35 inserted, zero rejected. These are snapshot ingestion facts, not confirmation of starting XI.

## Outstanding gates
1. Reconcile default-branch workflow file state and workflow UI/dispatch access.
2. Verify BSD secret presence without exposing its value; execute bounded historical and upcoming probes and inspect their summaries.
3. Resolve BSD repeated shot-key semantics and match aggregate discrepancy; do not deduplicate by assumption.
4. Obtain written BSD clarification for private betting-informed prediction use and upstream rights.
5. Keep PitchAPI excluded from betting model features under its 2026-12-28 terms; preserve records.
6. Verify XGMind payload hashes byte-for-byte and establish source observation timestamps/provenance.
7. Verify source-level pre-kickoff availability for locks; lock timestamp checks alone are insufficient.
8. Reach at least 100 eligible verified locks and at least 20 per league prospectively; no retrospective fabrication.
9. Complete model-specific walk-forward comparisons with source separation and no coefficient changes.

## Safety
No Supabase writes. No main-branch writes. No PR merges. No paid API calls. No changes to 529-match archive, model coefficients, forecast locks or historical source payloads.
