# V158 — Phase 1 closeout work update
Date: 2026-12-14

## Completed in this pass
- StrikerAPI authenticated five-league smoke test previously passed.
- 2026/27 xG sample audit: Premier League 8/8, La Liga 8/8, Bundesliga 8/8, Serie A 8/8 sampled matches had complete both-side ordinary xG and xg_point_in_time. Total 32/32; 956 shot rows.
- Ligue 1 sampling hit provider HTTP 429. Event dataset freshness and 100 completed fixtures were returned, but shot-level xG coverage remains UNKNOWN until a separate low-cost recovery sample runs.
- Patched the broader sample audit to add 2.1-second request pacing, bounded 429 retries, five samples per league and a 270-credit ceiling.
- Added .github/workflows/private-strikerapi-ligue1-recovery.yml: one Ligue 1 fixture only, 2.5-second pacing, bounded retry, strict estimated 20-credit ceiling.
- PitchAPI predicted lineup run 49359173339 succeeded: 3 PREDICTED_BOTH lineups inserted into private Supabase (3 submitted, 3 inserted, 0 duplicates); 10/10 raw manifest hashes verified; no rejected lineups. The 4 observed fixtures belonged to Serie A (2), Premier League (1), La Liga (1); no eligible Bundesliga/Ligue 1 fixtures occurred in the collection window.
- Modified pitchapi_collector.py to report all five league counters including zeroes, preventing absent fixtures from being silently omitted.
- Follow-on PitchAPI run 49359709551 was automatically triggered by that code change and is still in progress at the time of this report.
- Source collector unit tests run 49359709435 passed.
- Python regression tests run 49359709356 passed.

## Remaining action
Run the targeted Ligue 1 recovery workflow manually:
https://github.com/ufukblt/Futbol/actions/workflows/private-strikerapi-ligue1-recovery.yml
This should consume at most 13 estimated credits for the normal three calls, with a hard ceiling of 20. If the provider returns HTTP 429 or omits the remaining-credit header, the workflow stops and the result remains UNKNOWN.

## Closure status
Phase 1 remains OPEN / HOLD. A sample is not a full-season census. Other closure gates (all-provider rights matrix, timestamp/hash capture in prospective forecast locks, sufficient real immutable pre-match locks, and 11footy stale/incomplete disposition) are still required. Do not advance to Phase 2 until all gates are independently evidenced.
