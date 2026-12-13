# V64 Remaining Blockers

Status: **OPEN — production HOLD**.

| Blocker | Current evidence | Required closure evidence |
|---|---|---|
| OpenFootball result freshness | CC0 data and 96/96 team roster map, but 2026/27 source file content commit remains 22 Sep 2026 (stale) | Fresh per-file content commit <=72h, then exact fixture and score reconciliation |
| OpenFootball score conflicts | NOT_EVALUATED / null; no eligible fresh OpenFootball result pair | Actual three-source comparison with verified fixture identity |
| ESPN roster coverage | 94/96 teams observed in the persisted event window; AJ Auxerre and Toulouse remain unknown | Fresh official/authorized roster evidence; never infer |
| Full ESPN fixture horizon | Baseline main run had 72 events and 3 Open-Matchday fixtures outside the ESPN window; feature branch has 21-day horizon code but no live dispatch evidence | Feature-branch live run and exact 21-day reconciliation |
| Open-Matchday result completeness | 21 fixtures from 12 Dec remain overdue and `SCHEDULED_OR_UNKNOWN` across all five leagues (PL 4, La Liga 4, Bundesliga 5, Serie A 3, Ligue 1 5); all leagues currently ineligible for Form locks | Resolve every overdue fixture to verified completed score or explicit postponed/cancelled/abandoned state; fresh per-league result snapshots |
| Current xG/xGA | 0 verified xG/xGA observations in the 13 Dec normalized source snapshot; 4 Dec XGMind snapshot exceeds 12-hour lock freshness | Licensed provider payloads, exact match crosswalk, capture timestamps, five-league fixture-level coverage and PIT QA |
| Confirmed/probable lineups | 0 verified current normalized lineup observations | Official team sheets or licensed provider response with publish/capture timestamps and exact fixture joins |
| Injuries/suspensions | 0 verified evidence-backed current records | Official/authorized evidence, reason codes and timestamps; absence is not an injury |
| Odds/open-close movement | 0 verified bookmaker odds observations; EV disabled | Licensed timestamped bookmaker/market/selection history and genuine open/close evidence |
| Referee/card history | Current match-specific referee assignments unverified | Exact fixture assignments and referee history with source timestamps |
| Persistent SQLite production archive | Disposable 529-match mirror backup/restore SHA-256 rehearsal passed; not the full V64 schema or persistent deployment | Full V64 schema import, owner-controlled persistent deployment, encryption, scheduled off-site backup, restore drill and count reconciliation |
| V26 model parity in live lock pipeline | Retrospective chronological replay reproduced 303 V26 rows and 102 V27 rows closely; current lock engine is still the separate repository Form/xG/Harman research engine | Explicit V26 lock-engine integration and independent prospective parity evidence; keep model families separate |
| Three-window validation | Matched retrospective 301-fixture comparison across Form/xG/Harman50/V26 completed; V26 led LL/Brier in three windows but Harman50 led overall 1X2 accuracy | 100+ genuine immutable prospective locks across >=3 chronological windows, per-league metrics and bootstrap intervals |
| Scoreline calibration | Historical retrospective comparison only; exact-score accuracy remains low | Larger genuine out-of-sample score calibration and per-league reliability evidence |
| Corner/card/shot models | Historical and completed-match statistics coverage partial; no validated prospective model | Licensed/eligible data and independent walk-forward metrics |
| Prospective locks | **0 genuine locks**; all five leagues currently blocked by overdue unresolved 12 Dec fixtures | >=100 genuine locks, >=20 per league, across >=3 chronological windows; no synthetic tests count |
| Production release | Critical source, rights, database and prospective gates remain open | Every release gate PASS; no synthetic-test substitution |

## Latest verified evidence — 2026-12-13

- Exact current PR head: `40b66f498a710ccd2095716ece3950f454176152`.
- Python regression suite: **237 passed, 1 skipped** ([run 49103340512](https://github.com/ufukblt/Futbol/actions/runs/49103340512)); source collector suite: **31 passed** ([run 49103340509](https://github.com/ufukblt/Futbol/actions/runs/49103340509)); latest Offline Model QA: **66 passed** ([run 49102942254](https://github.com/ufukblt/Futbol/actions/runs/49102942254)).
- Real main-branch public-source baseline run 49079193912: Open-Matchday 15/15 files; ESPN 75/75 requests, 72 events; 1,752 fixtures; 11,090 normalized observations; zero orphan observations and zero invalid observation timestamps.
- Result data: latest row 6 Dec for Premier League and 11 Dec for the other four leagues. In addition, 21 Dec 12 fixtures remain overdue/unresolved across all five leagues; therefore all five leagues are currently blocked for prospective Form locks.
- Completed-match goals are populated for all current result rows; shots/corners/cards coverage 98.69–100%. These are historical completed-match stats, not xG or future-fixture coverage.
- Current normalized observations contain zero xG/xGA, lineups, injuries/suspensions, bookmaker odds/movement or referee assignments.
- V26 retrospective replay: 303/303 forecasts; home/away lambda MAE 0.0000537643 / 0.0000458865; top-score agreement 303/303. V27 102-row replay also matched closely. The live lock engine remains a separate research model.
- Matched Form/xG/Harman50/V26 retrospective comparison: 301 common fixtures across three windows. V26 led log loss/Brier in each window; Harman50 led overall 1X2 accuracy. No blending or production promotion.
- Disposable SQLite restore rehearsal: 529 match/xG rows, exact backup/restore hash, integrity/FK checks clean, wrong digest rejected. This is not persistent production DB validation.
- Added `audit_result_completeness.py` to produce sanitized per-league overdue-result reports in both scheduled snapshots and the manual free-source probe. The feature-branch daily workflow was skipped by its main-only guard; the manual free-source probe has not been dispatched. Added `pitchapi_coverage_report.py` and a private PitchAPI workflow to measure per-league shot-xG completeness, confirmed/probable lineups and five-match team-history coverage without publishing raw payloads; no API key or live payload has been used.
- Prospective readiness correction: 0 eligible leagues, 0 Form candidates and 0 accepted immutable locks. The previous 22-candidate history-only count is superseded by the overdue-result completeness gate.

## Release boundary

- PR #5 remains Draft / HOLD / unmerged.
- No Phase 2, deployment, main merge or production promotion.
- Do not close blockers based only on unit tests, stale source availability, or inferred values.