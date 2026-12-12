# V64 Release Gate Report

Decision: **PARTIALLY COMPLETE / HOLD**

| Gate | Status | Evidence |
|---|---|---|
| Separate feature branch; main preserved | PASS | V64 branch and draft PR |
| V63 history retained | PASS | PR #3 stacked on V63 PR #2 |
| Conservative source reconciliation code | PASS (code/tests) | V64 reconciler and tests |
| Complete five-league alias crosswalk | OPEN | Only small reviewed PL crosswalk |
| Fresh OpenFootball verification | FAIL | Upstream data stale |
| Source/license audit | PARTIAL | Restrictions documented; provider payload rights remain |
| Current xG feed | FAIL | No verified current xG rows |
| Lineup/injury feed | FAIL | No verified normalized observations |
| Timestamped odds | FAIL | No verified odds snapshots |
| Form/xG/Harman parity to V26 workbook | OPEN | Private workbook unavailable in public runner |
| Three-window per-league walk-forward | OPEN | Historical research only |
| Corner/card/shot production models | OPEN | Data/model evidence insufficient |
| 100 real prospective locks | FAIL | 0 verified |
| Regression CI | PASS | Latest run 49039062076: 116 tests passed |
| Production automation | PARTIAL | Existing scheduled collector; V64 reconciliation not yet proven in daily production run |
| Backup/restore QA | OPEN | Not executed against production archive |

A passing CI job does not override any failed data, licensing or prospective evidence gate.
