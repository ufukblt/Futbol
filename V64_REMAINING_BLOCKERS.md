# V64 Remaining Blockers — Phase 1

Status: OPEN — production HOLD.

| Blocker | Current evidence | Required closure evidence |
|---|---|---|
| OpenFootball snapshot | No current `openfootball_snapshots/latest.json` in V64 branch; previously inspected upstream files were stale | Fresh upstream snapshot within 72h, raw SHA-256 and exact row-level reconciliation |
| Complete team roster alias coverage | Open-Matchday ↔ ESPN aliases exist in all five leagues; OpenFootball aliases only PL 8 entries | Full observed source rosters, reviewed aliases and zero unresolved ambiguous joins on eligible fixtures |
| Strict fixture reconciliation | Freshness and 15-minute kickoff gate implemented and unit-tested; not yet run against latest persisted source pair | Persisted run report with per-league matched/unmatched/ambiguous/kickoff-conflict counts |
| Score conflicts | Current OpenFootball source pair unavailable; conflict count null, not zero | Eligible source-pair comparison with exact fixture identity and score conflict evidence |
| Full SQLite import | Importer and controlled integration tests pass | Import all 1,752 normalized fixtures/observations, reconcile counts and preserve source provenance |
| Migration integrity | Migration-name ledger implemented; no migration checksum verification | Add checksum protection and test migration drift before production DB use |
| Current xG | No live verified xG observations in normalized snapshot | Licensed provider payloads, point-in-time timestamps, five-league coverage and QA |
| Confirmed lineups | No verified normalized lineup observations | Provider/official team sheets with published/captured timestamps and exact fixture joins |
| Injuries/suspensions | No verified manual/provider evidence in normalized snapshot | Evidence-backed records; squad absence must not be called injury |
| Odds/open-close movement | No verified normalized odds observations | Licensed time-stamped odds snapshots and movement series |
| Referee/card features | Match-specific appointments and historical joins unverified | Exact fixture appointment join and referee-match card history |
| V26 model parity | Canonical workbook exists in Library; parity not run in this Phase 1 | Secure execution and numerical parity report |
| Prospective locks | 0 genuine locks verified | >=100 genuine locks; >=20 per league; three chronological windows |
| Corner/card/shot models | Current source coverage incomplete; no validated independent production models | Sufficient eligible historical samples and out-of-sample metric reports |
| Scoreline calibration | Challenger distribution code is implemented and unit-tested; confidence is not assigned | Three-window genuine walk-forward evaluation, per-league reliability curves and bootstrap intervals |
| Backup/restore | SQLite backup/restore helper and unit tests added | Execute scheduled backups and restore drills against the actual production archive |
| Release gate | Research-only / HOLD | All required gates in V64 release report PASS |

Do not close any row based on synthetic tests, source availability alone, or provider marketing claims.
