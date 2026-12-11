# V45 — Schedule ID crosswalk and provider error semantics
Updated: 2026-12-12

## New implementation
- `strikerapi_schedule_crosswalk.py` calls StrikerAPI `get_schedule` (2 credits) and saves the raw response, SHA-256, UTC retrieval time, and a CSV crosswalk to primary fixtures.
- Required primary CSV columns: `date,league,home_team,away_team`.
- Reconciliation uses exact normalized home team + away team + UTC calendar date. It does not reverse home/away, apply fuzzy similarity, or invent aliases.
- A unique exact match receives the StrikerAPI `game_id` and source team IDs. Multiple exact candidates become `AMBIGUOUS_MULTIPLE_EXACT`; no candidate becomes `UNMATCHED`.
- The primary fixture's league label is retained. StrikerAPI's broad `soccer` schedule can contain other competitions, so the primary five-league fixture list is the scope gate. A schedule result alone is never assumed to be one of the five target leagues.
- `test_strikerapi_schedule_crosswalk.py` tests exact joins, reversed home/away rejection and ambiguous duplicate rejection.
- `strikerapi_schedule_crosswalk.py` is now included in CI.

## PitchAPI error semantics improvement
- HTTP 404 bodies are parsed and provider error codes/messages are preserved. The collector no longer collapses all 404s into a generic `NOT_FOUND`.
- This preserves distinctions such as `ANALYTICS_UNAVAILABLE` versus resource-not-found when the provider supplies those codes.
- A successful HTTP response carrying an error envelope is tagged as a provider error, not silently treated as valid data.
- Provider request IDs and collector status/message are included in raw snapshot manifest records where supplied.

## Provider documentation checked
- StrikerAPI `get_schedule`: 2 credits; upcoming fixtures; broad `soccer` plus supported league slugs; returns game ID, teams, date and median three-way line.
- StrikerAPI `get_odds`: opening/closing and sportsbook fields exist, but `captured_at=null` explicitly means capture time unknown and must not be used as a point-in-time pre-match feature.
- StrikerAPI's 500-credit monthly free allowance remains a strict resource constraint. Schedule crosswalk costs 2 credits per call.
- Source docs: https://strikerapi.com/docs/get-schedule and https://strikerapi.com/docs/get-odds

## Validation status
- GitHub Actions run #15 (commit 96362c410e0ae57f7fcc0e11406de5285a433bff) completed SUCCESS; the mocked collector/audit and exact schedule-crosswalk test suite passed. Run: https://github.com/ufukblt/Futbol/actions/runs/48895570029
- Live StrikerAPI request remains unverified until `STRIKERAPI_API_KEY` is configured in GitHub Actions Secrets or another secure environment.
- The collector writes raw responses locally. Do not publish raw provider data or Actions artifacts from the public repository without rights/storage approval.
- No API key is stored in code, chat or repository.
- Model status remains HOLD / research-validation. No new source data is yet promoted into Form, xG or Harman models.
