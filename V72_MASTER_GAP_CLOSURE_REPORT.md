# V72 Master Gap Closure Report
Date: 2027-01-02 (Europe/Istanbul, UTC+3)
Branch: `v72/phase1-git-tree-and-lock-audit-20270102`
Base: V71 head `7eaad668d6a01c67c3572856a753e6a890bdf992`
Decision: **PHASE 1 HOLD**

## New verified findings
1. Direct recursive Git tree for main commit `f33b2b02d3d53e9b03b2d2f066b67272ad8cdfa3` is complete (369 entries, not truncated). Neither BSD workflow YAML file exists on main.
2. Actions metadata still reports two active workflow records with IDs 469734706 and 469730222. This conflicts with current main tree membership and is recorded as registry/tree inconsistency, not proof of executable workflow.
3. Branch-specific Actions run query for V71 returned zero runs.
4. Complete 504-row audit exported to `V72_FORECAST_LOCK_504_ROW_AUDIT.csv`.
5. The 504 rows split as Form V1 390, Form V2 39, PitchAPI combined 75.
6. 75 rows (all PitchAPI) have explicit source observation timestamps; 429 do not. Form V1 and V2 records carry snapshot references but not source observation timestamps in the audited lock JSON.
7. 75/504 have both team IDs. All 504 record SHA fields and source snapshot arrays are present, but no independent recomputation of all hashes was possible.
8. XGMind live table still has 7,756 rows, 918 quarantine, 19 manifests; every row has a 64-character match_payload_sha256 field and a single common snapshot SHA/blob/commit lineage. This is field-presence/lineage evidence, not byte-level recomputation.

## VERIFIED
- Main tree absence of both BSD workflow YAML files.
- Main protection API says protected=false and protection.enabled=false.
- 504 row export completed.
- 504 timestamp ordering checks and per-model/source-ID counts.
- XGMind current counts and manifest lineage field presence.

## PARTIALLY VERIFIED
- Action registry says workflows active, but tree contradicts this.
- Forecast hash/snapshot fields exist but are not recomputed against original source bytes.
- XGMind per-row payload hashes exist, but raw bytes unavailable.
- BSD public documentation and license have been reviewed, but no actual current five-league data sample.

## UNVERIFIED
- Workflow execution and artifact generation.
- BSD API secret presence.
- BSD betting-specific written permission and upstream rights.
- Current BSD five-league field matrix and duplicate shot root causes.
- Complete source PIT for 504 locks.
- 100 eligible locks and 20 per league (0 currently eligible).
- Independent Form/xG/Harman walk-forward comparison.

## Safety
Only GitHub isolated branch writes. Supabase SELECT only. No main changes, no PR merges, no paid calls, no provider payload publication, no archive/model/forecast mutation.
