# V64 Remaining Blockers — Phase 1

Status: OPEN — production HOLD.

| Blocker | Current evidence | Required closure evidence |
|---|---|---|
| OpenFootball current fixtures/results | Team identity roster is crosswalked 96/96 from upstream 2026/27 files, but the source commit is stale (2026-09-22); no fresh eligible OpenFootball result snapshot is present | Fresh upstream snapshot within 72h, raw SHA-256 and exact row-level fixture/score reconciliation |
| ESPN Ligue 1 roster window | ESPN observed-window roster is 94/96; AJ Auxerre and Toulouse FC are unobserved and remain UNKNOWN | Fresh ESPN scoreboard window or other licensed source observing both teams with exact IDs |
| OpenFootball ↔ Open-Matchday result reconciliation | Cannot verify scores without a current OpenFootball result snapshot | Persisted exact fixture and score reconciliation with per-league matched/unmatched/ambiguous/conflict counts |
| Score conflicts | Current eligible OpenFootball score source unavailable; conflict count null, not zero | Eligible source-pair comparison with exact fixture identity and score evidence |
| Strict Open-Matchday ↔ ESPN fixture reconciliation | PASS: both snapshots FRESH, 90/90 current-window joins pass the <=15m kickoff rule; PL 27, La Liga 19, Bundesliga 17, Serie A 19, Ligue 1 8 | Maintain daily fresh snapshots; extend coverage beyond the current ESPN window |
| Full SQLite production archive | Full 1,752 normalized snapshot import passes in a temporary DB: 1,752 fixtures, 10,946 observations imported, 180 provenance-incomplete observations skipped, 661 results, 1,312 team stats, 0 FK orphans | Persistent production database deployment, scheduled backup and restore drill |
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
| Release gate | Research-only / HOLD | All required gates in V64 release report PASS |

Do not close any row based on synthetic tests, stale roster data, source availability alone, or provider marketing claims.
