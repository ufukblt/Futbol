# V141 — StrikerAPI point-in-time xG and source provenance controls
Audit date: 2026-12-14
Phase 1 ACTIVE / HOLD.

## Confirmed documentation findings
- Five target leagues are named in the provider's coverage overview.
- API has 33 tools, REST and MCP, 500 free credits/month, no card; calls cost 1–25 credits; 60 requests/minute above 100 credits, 10/minute below.
- xG is the provider's own location model fitted on each league's shots.
- Crucial distinction: ordinary xG is NOT point-in-time; refitting the model can revalue historical shots. xg_point_in_time is fitted only on earlier seasons and is the provider's leakage-safe historical value for backtests.
- Events and box scores update daily, after matches; lineups are generally available live when clubs publish the team sheet, usually around one hour before kickoff.
- Provider has no record-level revision history; corrections overwrite previous records. Provider states it combines public sources and archives but does not publish a source list per dataset. No SLA; data can be wrong, late, incomplete, duplicated or changed.
- Usage terms explicitly allow storage while account open, own-model training, research, backtesting, commercial apps and derived forecasts/probabilities, including betting research subject to local laws. Raw data cannot be re-sold/re-distributed as a dataset, feed, file or API. No league rights are granted.

Official sources:
- https://strikerapi.com/docs
- https://strikerapi.com/docs/usage-rights
- https://strikerapi.com/docs/timing-and-rights
- https://strikerapi.com/updates

## Operational choice
StrikerAPI remains the leading rights-transparent API candidate for internal model work and derived outputs, but is not activated because there is no connected API key or authenticated response. The free 500-credit quota is adequate for a narrow smoke test, not assumed sufficient for full historical backfill.

## Mandatory model controls
1. Historical walk-forward tests must use xg_point_in_time, never ordinary refitted xG as a pre-match feature.
2. Ordinary xG is treated as post-match/audit data unless the exact row's timestamp and feature timing prove otherwise.
3. Lineup endpoint is not a probable-XI forecast feed; it is an announced team sheet, usually about an hour before kickoff. Keep it separate from LeagueSpy predicted XI.
4. Capture every response locally with retrieved_at_utc, request parameters, season, league, fixture IDs, endpoint name and SHA-256. This compensates for provider's lack of record revision history.
5. Preserve provider source/model labels. Do not merge with PitchAPI, XGMind, 11footy or OpenPlay.
6. Verify per-endpoint league coverage and null rates before use; coverage marketing is not a row-level QA result.
7. Do not redistribute raw data; keep account active while any commercial product uses the service.

## Status
Rights for own-model training and derived commercial outputs are explicit in provider terms. Upstream provenance, exact per-league field coverage and live API behavior remain operational limitations. No key or secret was created, no API calls billed, no data fetched, and no coefficients changed.