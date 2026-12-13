# V64 Prospective Lock Report

**Status: BLOCKED / HOLD — 0 genuine locks.**

- Required target: at least 100 unique immutable pre-kickoff locks, at least 20 per league, across at least three chronological windows.
- Current public main-branch baseline snapshot was captured 2026-12-13 06:56 UTC. At 10:56 UTC, 69 ESPN-reconciled future fixtures remained pre-kickoff within the 14-day horizon.
- Full normalized fixture recheck found 21 overdue 12 Dec fixtures still marked `SCHEDULED_OR_UNKNOWN`: Premier League 4, La Liga 4, Bundesliga 5, Serie A 3, Ligue 1 5. This blocks all five leagues for current-form locks until the missing results are verified.
- The earlier history-count-only estimate of 22 Form-only candidates is superseded. Under the corrected result-completeness gate, eligible leagues = 0, Form candidates = 0, accepted locks = 0.
- The lock runner now requires normalized fixtures/observations, exact source-manifest SHA-256 and capture-time matching, explicit Open-Matchday aliases, complete score pairs, per-league 72-hour latest-result freshness, and an overdue unresolved/completed-without-score gate.
- Current normalized source observations contain no verified xG/xGA, lineup, injury/suspension, bookmaker odds/movement or referee data. xG and Harman50 remain NULL; stale workbook xG is not borrowed.
- Public GitHub runner still does not have the private canonical workbook. Lock execution is documented for a private/local environment; raw source/provider payloads and the canonical workbook must not be published.
- Synthetic unit tests are not genuine locks and do not count toward the target.

Evidence: [source baseline run 49079193912](https://github.com/ufukblt/Futbol/actions/runs/49079193912); [latest Python regression 49101763352](https://github.com/ufukblt/Futbol/actions/runs/49101763352); [latest source collector tests 49101763348](https://github.com/ufukblt/Futbol/actions/runs/49101763348).

**No historical forecasts have been backfilled as locks. No lock has been created after kickoff. Production release remains HOLD.**