# V64 Release Gate Report

Decision: **PARTIALLY COMPLETE / HOLD**

| Gate | Status | Evidence |
|---|---|---|
| Separate feature branch; main preserved | PASS | V64 branch and stacked draft PR #3 |
| V63 history retained | PASS | PR #2 remains open/unmerged; PR #3 targets V63 branch |
| Conservative source reconciliation code | PASS (code/tests) | Dual-source 72h freshness, exact identity and conflict handling |
| Open-Matchday/ESPN explicit alias crosswalk | PASS (listed entries only) | Five leagues; canonical target sets match for all reviewed aliases |
| OpenFootball five-league alias crosswalk | OPEN | 8 explicit PL aliases only |
| Fresh OpenFootball verification | FAIL | Upstream data stale |
| Source/license audit | PARTIAL | Restrictions documented; provider rights still constrain use |
| Current xG feed | FAIL | No verified current xG rows |
| Lineup/injury feed | FAIL | No verified normalized observations |
| Timestamped odds | FAIL | No verified odds snapshots |
| Scoreline distribution math | PASS (implementation/tests only) | Poisson, Dixon-Coles and bivariate Poisson challenger; no calibration/promotion |
| Normalized SQLite importer | PASS (synthetic integration tests) | Provenance and idempotence covered; full persisted dataset import not run |
| Form/xG/Harman parity to V26 workbook | OPEN | Private workbook unavailable in public runner |
| Three-window per-league walk-forward | OPEN | Historical research only |
| Corner/card/shot production models | OPEN | Data/model evidence insufficient |
| 100 real prospective locks | FAIL | 0 verified |
| Regression CI | PASS | Run 49039859666: 144 tests passed |
| Daily automation | PARTIAL | V64 step added; actual scheduled run on main not yet proven |
| Backup/restore helper | PASS (unit tests) | SQLite backup/restore tested; production archive restore drill open |
| Team/player/referee schema | PASS (migration/tests) | Migration 002 adds normalized tables; no live rows asserted |

Passing CI does not override failed data, licensing or prospective evidence gates.
