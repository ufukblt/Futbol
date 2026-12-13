# V64 Remaining Blockers

Status: **OPEN — production HOLD**.

| Blocker | Current evidence | Required closure evidence |
|---|---|---|
| Fresh OpenFootball result snapshot | Current roster map covers 96/96 teams, but upstream snapshot commit is 2026-09-22 and stale | Fresh <=72h source manifest and raw snapshot, then exact fixture and score reconciliation |
| OpenFootball score conflicts | NOT_EVALUATED / null because no eligible current source pair | Actual source-pair comparison with verified canonical fixture identity |
| ESPN roster coverage | 94/96 in observed window; AJ Auxerre and Toulouse FC unknown | Fresh official/authorized ESPN or other source observations; never infer |
| Full-season ESPN reconciliation | 90/90 strict joins in current 15-day comparison window; 1,662 fixtures outside window | Expanded time-window snapshots and exact fixture joins |
| Current xG/xGA | No verified current xG rows | Licensed provider payloads, point-in-time snapshots, five-league coverage and QA |
| Confirmed lineups | No verified normalized lineup observations | Official team sheets/provider feed with publish/capture timestamps and exact fixture joins |
| Injuries/suspensions | No verified evidence-backed records | Reliable source evidence; inferred absence must not be called injury |
| Odds/open-close movement | No verified odds observations | Licensed time-stamped opening/current/closing odds and movement history |
| Referee/card history | Match-specific referee joins unverified | Exact fixture assignments and referee historical cards |
| Persistent SQLite production archive | Full 1,752 fixture import passes in temporary CI database | Owner-controlled persistent deployment, count reconciliation, scheduled backup and restore drill |
| Model parity | Canonical 529-match workbook read-only audited; numerical V26 parity not run | Secure model execution and numerical parity report |
| Walk-forward validation | Existing 356-match retrospective research only | Three chronological windows, per-league metrics and bootstrap intervals |
| Scoreline calibration | Poisson/DC/bivariate challenger code passes mathematical tests; no confidence labels | Genuine out-of-sample calibration and per-league reliability evidence |
| Corner/card/shot models | Source coverage partial; no validated production models | Eligible historical data and independent walk-forward metrics |
| Prospective locks | 0 genuine locks verified | >=100 genuine locks, >=20 per league, three chronological windows |
| Production release | Multiple critical gates remain open | Every release gate PASS; no synthetic-test substitution |

The following are already implemented and test-verified: deterministic canonical match IDs, five-league identity alias maps, strict windowed ESPN comparison: 69 MATCHED plus 3 OUTSIDE_ESPN_EVENT_WINDOW, full temporary SQLite import, checksummed migrations, database temporal guards and backup/restore helpers.

Do not close any blocker based only on unit tests, stale source availability, or inferred values.


## Latest superseding Phase 1 blocker evidence — 2026-12-13

- 180 Python tests and 31 source collector tests pass.
- Strict Open-Matchday ↔ ESPN: 69 MATCHED, 3 OUTSIDE_ESPN_EVENT_WINDOW, 0 true team-pair mismatches, 0 ambiguous, 0 kickoff conflicts.
- The three 27 December fixtures are beyond the ESPN event window ending 26 December; they are not alias failures.
- Latest strict adapter import: 1,752 fixtures, 12,398 observations, 661 results, 1,312 team-stat rows, 0 provenance skips, integrity/FK clean.
- OpenFootball score comparison remains NOT_EVALUATED/null.
