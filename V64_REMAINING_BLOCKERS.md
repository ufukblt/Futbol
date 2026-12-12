# V64 Remaining Blockers

Status: OPEN — production HOLD.

| Blocker | Current evidence | Required closure evidence |
|---|---|---|
| OpenFootball freshness | Latest inspected upstream file commit 2026-09-22; stale | Fresh upstream file commit within 72h plus checksum and row-level reconciliation |
| Five-league alias crosswalk | Existing Open-Matchday↔ESPN aliases; V64 adds limited PL OpenFootball aliases | Reviewed source-specific aliases and zero unresolved ambiguous identity cases in eligible sample |
| Current xG | No live verified xG observations in normalized snapshot | Licensed provider payloads, point-in-time timestamps, five-league coverage and QA |
| Confirmed lineups | No verified normalized lineup observations | Provider/official team sheets with published/captured timestamps and exact fixture joins |
| Injuries/suspensions | No verified manual/provider evidence in normalized snapshot | Evidence-backed records; squad absence must not be called injury |
| Odds/open-close movement | No verified normalized odds observations | Licensed time-stamped odds snapshots and movement series |
| Referee/card features | Match-specific appointments and historical joins unverified | Exact fixture appointment join and referee-match card history |
| V26 model parity | Repository research engine explicitly NOT_VERIFIED | Private canonical workbook execution and numerical parity report |
| Private workbook access | Not present in public GitHub runner | Owner-controlled secure execution; never commit private workbook publicly |
| Prospective locks | 0 genuine locks in V63 public runner | >=100 genuine locks; >=20 per league; three chronological windows |
| Corner/card/shot models | Current source coverage incomplete; no validated independent production models | Sufficient eligible historical samples and out-of-sample metric reports |
| Scoreline calibration | Challenger distribution code is implemented and unit-tested; confidence is not assigned | Three-window genuine walk-forward evaluation, per-league reliability curves and bootstrap intervals |
| Backup/restore | SQLite backup/restore helper and unit tests added | Execute scheduled backups and restore drills against the actual production archive |
| Release gate | Research-only / HOLD | All required gates in V64 release report PASS |

Do not close any row based on synthetic tests, source availability alone, or a provider's marketing claims.
