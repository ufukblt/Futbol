# V64 Release Gate Report — Phase 1

Decision: **PARTIALLY COMPLETE / HOLD**

| Gate | Status | Evidence |
|---|---|---|
| Separate V64 branch; main preserved | PASS | V64 branch and draft PR #3 |
| V63 history retained | PASS | PR #2 remains open/unmerged; V64 stacked on V63 |
| Canonical 529-match workbook preserved | PASS | Read-only integrity audit; SHA recorded; no edits |
| Canonical match ID implementation | PASS | Stable UTC-normalized, direction-preserving IDs |
| Five-league identity alias registry | PASS (identity only) | OpenFootball 96/96; Open-Matchday 96/96; ESPN 94/96; AJ Auxerre/Toulouse unknown |
| Strict Open-Matchday ↔ ESPN reconciliation | PASS (comparison window only) | 69 MATCHED; 3 OUTSIDE_ESPN_EVENT_WINDOW; both snapshots FRESH; 0 true team-pair mismatches; kickoff tolerance <=15m |
| Fresh OpenFootball result verification | FAIL / OPEN | Upstream roster snapshot dated 2026-09-22; no current eligible result manifest |
| Data-quality validation | PASS | 180 tests plus strict persisted-snapshot QA |
| SQLite schema and migrations | PASS (test scope) | Core, team/player/referee, provenance and UTC migrations; checksummed migration ledger |
| Full 1,752-fixture normalized import | PASS (temporary test DB) | 1,752 fixtures; 12,398 observations; 0 provenance skips; 661 results; 1,312 team-stat rows; 0 FK violations |
| Persistent production database and restore drill | OPEN | No persistent production DB populated or restored |
| Current licensed xG feed | FAIL | No verified current xG observations |
| Confirmed lineup/injury feed | FAIL | No verified normalized observations |
| Timestamped odds | FAIL | No verified odds snapshots |
| Referee assignment/history | OPEN | Match-specific joins unverified |
| V26 model parity | OPEN | Workbook exists in Library; numerical parity not run |
| Three-window per-league walk-forward | OPEN | Historical research only |
| Corner/card/shot production models | OPEN | Data/model evidence insufficient |
| 100 real prospective locks | FAIL | 0 verified |
| Regression CI and strict snapshot QA | PASS | Run 49043648607: 180 tests + strict QA; source collector run 49043648648: 31 passed |
| Daily automation | PARTIAL | V64 workflow changes tested on PR; successful scheduled production run on main not proven |

Passing CI does not override failed data, licensing or prospective evidence gates.


## Latest superseding checkpoint — 2026-12-13

- [Python regression and strict snapshot QA](https://github.com/ufukblt/Futbol/actions/runs/49043648607): 180 passed.
- [Source collector regression](https://github.com/ufukblt/Futbol/actions/runs/49043648648): 31 passed.
- 69 Open-Matchday ↔ ESPN strict joins; 3 fixtures OUTSIDE_ESPN_EVENT_WINDOW; zero true pair mismatches, ambiguity or kickoff conflicts.
- 1,752 fixtures and 12,398 observations imported to temporary SQLite; 661 results, 1,312 team stats; zero provenance skips and zero FK violations.
- OpenFootball score verification remains NOT_EVALUATED/null; no fresh eligible manifest.
