# V157 — Phase 1 critical evidence update
Date: 2026-12-14
Phase 1: OPEN / HOLD.

## StrikerAPI 2026/27 sampled coverage audit — first attempt
Workflow run: 49359234837
URL: https://github.com/ufukblt/Futbol/actions/runs/49359234837
Result: FAILED due HTTP 429 rate limit, not an xG data-quality failure.

Confirmed from the run log:
- Premier League: 8/8 sampled matches had both-side shot rows; 8/8 complete ordinary xG; 8/8 complete xg_point_in_time; 230 shot rows.
- La Liga: 8/8 complete ordinary xG and PIT xG; 225 shot rows.
- Bundesliga: 8/8 complete ordinary xG and PIT xG; 263 shot rows.
- Serie A: 8/8 complete ordinary xG and PIT xG; 238 shot rows.
- Ligue 1: event freshness returned fresh and 100 completed matches were listed, but shot-event sampling hit HTTP 429 before completion. No Ligue 1 xG coverage conclusion is drawn.
- Four leagues produced 32 completed-match samples and 956 shot rows, with both-side xG and PIT xG complete in all 32 sampled matches.
- Workflow estimated 365 credits used and could not read a remaining-credit header after the rate-limit response. This is an estimate, not confirmed billing.

## Rate-limit remediation
- Existing 40-match workflow was patched to pace requests at 2.1 seconds, retry HTTP 429 with bounded Retry-After handling, and reduce sample to 5 per league / max estimated 270 credits.
- Added a separate Ligue 1-only recovery workflow capped at 20 estimated credits, paced at 2.5 seconds, one completed match only. It is the next manual action.
- No automatic assumption that HTTP 429 was free; failed request costs are conservatively counted in the script.

## PitchAPI predicted lineup run
Workflow run: 49359173339
URL: https://github.com/ufukblt/Futbol/actions/runs/49359173339
Result: success.
- Four target-league fixtures were seen in the 2026-12-14 through 2026-12-16 date window.
- 64 non-target/unclassified matches skipped.
- 10 raw payloads collected; manifest integrity: 10/10 verified, zero SHA-256 mismatches, zero byte-count mismatches, zero missing payloads.
- Three normalized lineups, all PREDICTED_BOTH, zero rejected.
- Supabase ingestion_run_id 26; 3 submitted, 3 inserted, 0 duplicates.
- League counts in the run: Serie A 2, Premier League 1, La Liga 1. Bundesliga and Ligue 1 had zero eligible fixtures in this collection window; this is not evidence of provider failure or absent league coverage.
- No confirmed XI was inferred from predicted lineups.

## Lineup observability fix
Updated pitchapi_collector.py so future manifests initialize all five target league counters at zero. A zero means no eligible target fixture was observed in that collection window, rather than silently omitting that league from the report. The path change triggers the existing PitchAPI workflow.

## Current decision
- StrikerAPI live authentication: PASS.
- StrikerAPI freshness: PASS across all five league event datasets.
- StrikerAPI xG/PIT sample coverage: PASS for 32 sampled matches in four leagues; Ligue 1 pending targeted recovery.
- PitchAPI live predicted lineups: PASS for 3 fixtures across 3 leagues in the observed window; other two leagues had no eligible fixtures in that window.
- SHA-256 integrity for PitchAPI raw manifest: PASS 10/10.
- 11footy: remains historical QA only; current-season stale/incomplete and NC restrictions remain.
- Phase 1 remains OPEN / HOLD until Ligue 1 recovery, broader xG coverage/denominators, prospective locks and remaining provider rights checks are complete.
