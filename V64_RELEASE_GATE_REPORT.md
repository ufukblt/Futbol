# V64 Release Gate Report — Phase 1

Decision: **PARTIALLY COMPLETE / HOLD**

| Gate | Status | Evidence |
|---|---|---|
| Separate V64 branch; main preserved | PASS | V64 branch and draft PR #3 |
| V63 history retained | PASS | PR #2 remains open/unmerged; V64 stacked on V63 |
| Canonical 529-match workbook preserved | PASS | Read-only inspection; hash recorded; no edits |
| Canonical match ID implementation | PASS | Stable UTC-normalized, direction-preserving IDs |
| Open-Matchday roster aliases | PASS (identity only) | 96/96 canonical teams across five leagues |
| OpenFootball roster aliases | PASS (identity only, stale) | 96/96 from upstream roster files committed 2026-09-22; not current result verification |
| ESPN observed-window roster | PARTIAL | 94/96; AJ Auxerre and Toulouse FC unobserved in Ligue 1 |
| Strict Open-Matchday ↔ ESPN fixture reconciliation | PASS | Both sources FRESH; 90/90 comparison-window records MATCHED within <=15m; per-league counts reported |
| OpenFootball current result/score verification | FAIL / OPEN | No current eligible OpenFootball manifest/result snapshot |
| Score-conflict count | NOT_COMPUTABLE | Null, not zero, because current OpenFootball score pair is unavailable |
| Data-quality validation | PASS | 167 tests plus strict normalized snapshot QA |
| SQLite schema and migrations | PASS (test scope) | Core + team/player/referee + provenance + UTC migrations |
| Full 1,752-fixture normalized import | PASS (temporary test DB) | 1,752 imported; 10,946 observations imported; 180 skipped missing provenance; 661 results; 1,312 team stats; 0 FK orphans |
| Persistent production database and restore drill | OPEN | No persistent production DB populated or restored |
| Current licensed xG feed | FAIL | No verified current xG observations |
| Confirmed lineup/injury feed | FAIL | No verified normalized observations |
| Timestamped odds | FAIL | No verified odds snapshots |
| Referee assignment/history | OPEN | Match-specific joins unverified |
| V26 model parity | OPEN | Workbook exists in Library; numerical parity not run in this phase |
| Three-window per-league walk-forward | OPEN | Historical research only |
| Corner/card/shot production models | OPEN | Data/model evidence insufficient |
| 100 real prospective locks | FAIL | 0 verified |
| Regression CI and strict snapshot QA | PASS | Run 49041144213: 167 tests, strict reconciliation, normalized QA and full temporary SQLite import passed; source collector run 49041144115: 31 tests passed |
| Daily automation | PARTIAL | V64 code added; successful scheduled production run on main not proven |

Passing CI does not override failed data, licensing or prospective evidence gates.
