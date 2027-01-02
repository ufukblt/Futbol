# V78 Remaining Blockers — Initial Register

Date: 2027-01-02 (Europe/Istanbul, UTC+3)

| ID | Blocker | Phase | Status | Required evidence/action |
|---|---|---|---|---|
| B01 | 529 archive immutability and full current checksum reconciliation | 1 | PARTIAL | Recompute against approved baseline without rewriting |
| B02 | >=100 rights-cleared prospective locks with per-league minimum | 1/4 | NOT VERIFIED | Inspect current lock cohort and prospective evidence; no retrospective creation |
| B03 | PIT xG source rights and availability | 1/2/3 | BLOCKED | Written rights + prospective snapshots |
| B04 | Bundesliga current-season date-cluster validation | 1 | OPEN | Re-run official fixture/result reconciliation |
| B05 | XGMind rolling hash/transfer gaps | 1/2 | OPEN | Reconcile source manifests and latest transfer |
| B06 | OpenPlay mirror/retrieval and rights | 1/2 | OPEN | Retrieve and verify original immutable source |
| B07 | BSD upstream provenance/rights and prospective PIT | 2 | BLOCKED | Written clarification + >=30 days prospective capture |
| B08 | BSD xG measured/estimated cohort and match/shot reconciliation | 2 | PARTIAL | Stratify and investigate outliers; never blend |
| B09 | Fresh Form/xG/Harman three-window comparison | 3 | NOT RUN | Matched eligible cohorts and all required metrics |
| B10 | Dixon-Coles/Bivariate Poisson independent implementation/evaluation | 3 | NOT IMPLEMENTED in offline engine | Research-only implementations/tests |
| B11 | Full production E2E pipeline | 4 | NOT VERIFIED | Real fixture-to-lock-to-audit test |
| B12 | Backup/restore and monitoring proof | 4 | NOT VERIFIED | Non-destructive restore drill + evidence |
| B13 | Workflow-wide permissions/secret/artifact audit | 4 | PARTIAL | Inspect all workflows and least privilege |
| B14 | Injury and confirmed XI point-in-time semantics | 1/2/4 | PARTIAL | Prospective observation timestamps and match-specific coverage |

This is an evidence register, not a claim that all blockers have been resolved.

## V78 remediation update

| ID | Latest status | Evidence |
|---|---|---|
| B08 | PARTIAL | BSD 100-match historical finished sample passed; 10 matches had estimated shot xG and match/shot reconciliation remains unresolved. |
| B13 | PARTIAL | V78 isolated 73-test gate passed. Workflow-wide security/permissions review remains open. |
| B15 | FIXED IN V78 BRANCH; MAIN NOT UPDATED | Empty local lock directory no longer causes a false integrity failure; actual tampered records remain hard failures. |
| B16 | FIXED IN V78 BRANCH | BSD collector accepts legacy three-value test doubles with explicit reconstructed-hash scope while preserving exact wire-byte hashes in production. |

The V78 changes are isolated. They have not been merged into main, so the existing main daily workflow behavior is unchanged until a separately reviewed merge.


## Full CI update

V78 full repository regression run [53221510131](https://github.com/ufukblt/Futbol/actions/runs/53221510131) completed SUCCESS on commit `d8fda99ff4b8f20b29b1d66bde511694492fcfca`. Repository regression, OpenFootball multi-season validation, XGMind Edge Function type-check and integration script compilation passed. This does not close the unresolved prospective/rights/model acceptance blockers.
