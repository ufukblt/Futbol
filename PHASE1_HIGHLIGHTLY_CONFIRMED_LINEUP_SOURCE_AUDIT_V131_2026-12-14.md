# V131 — Free confirmed-lineup source discovery: Highlightly
Audit date: 2026-12-14 UTC
Status: CONDITIONAL CANDIDATE — not connected, not ingested, not approved for model training/betting use.

## 1. Provider facts from current official documentation
Provider: Highlightly Football API
- Advertised coverage: 950+ leagues across 170+ countries, including Premier League, La Liga, Serie A, Bundesliga and Ligue 1.
- Free Basic plan: 100 requests/day; no credit card required.
- Confirmed lineups endpoint: `GET /lineups/{matchId}`.
- Availability window: from 40 minutes before kickoff until 120 minutes after.
- Refresh interval: once every 15 minutes.
- The response provides both teams' initial lineup, formation and substitutes.
- The match ID is obtained from the matches endpoint.
- The free plan includes lineups, match data, standings and player data; odds are not available on Basic/Free.

References:
- Product/pricing: https://highlightly.net/football-api/
- Lineup endpoint: https://highlightly.net/football-api/documentation/lineups/
- Documentation overview: https://highlightly.net/football-api/documentation/
- Pagination and quota headers: https://highlightly.net/football-api/documentation/getting-started/pagination/

## 2. Rights review
Highlightly's Terms of Service (last updated 2026-11-03) state that users may store API data and use it within their own applications/products, but may not supply raw or transformed data to third parties without prior written permission. The terms also describe database rights and prohibit systematic extraction/re-use of substantial portions to create a competing service.

The public terms reviewed do not explicitly grant machine-learning model-training rights or clarify use in a betting-oriented prediction product. Therefore:
- No raw or transformed redistribution.
- No public data dumps or competing dataset/feed.
- No production model-training or betting-related use until written provider clarification.
- Use only as a conditional technical candidate, not as a cleared provider.

Reference: https://highlightly.net/terms/

## 3. Scope limits
- This is a confirmed starting-XI source only when the endpoint returns a valid XI before kickoff. It does not supply a pre-match probable XI.
- The documented lineup endpoint can return data after kickoff too. Every record must be rejected for pre-match use unless `observed_at_utc < kickoff_utc`.
- The player profile endpoint exposes injury history, not a verified current fixture-level injury/suspension list. Do not substitute historical injury records for current availability.
- A 100-request/day allowance may support a focused five-league matchday workflow, but the exact number of fixtures and pagination costs must be measured before adoption.
- No API key is currently connected; no authenticated request, five-league response, quota header, or real lineup payload has been verified.

## 4. Recommended implementation gate
When a valid API key is configured as a GitHub Actions secret:
1. Query league/match coverage for all five leagues.
2. Collect the match IDs for the next 72 hours.
3. Request lineups only within the documented pre-kickoff window, respecting the 100/day quota and 15-minute refresh interval.
4. Preserve provider IDs, raw response hashes, retrieval timestamp, kickoff timestamp and the original provider namespace.
5. Accept a lineup only if both teams have exactly 11 unique starters and `observed_at_utc < kickoff_utc`.
6. Keep all missing, delayed or incomplete responses UNKNOWN; never infer a starting XI.
7. Keep the provider isolated from ESPN, API-Football, PitchAPI, XGMind and 11footy.

## 5. Decision
Highlightly is the strongest free confirmed-lineup candidate found in this pass, but it does not close the lineup gate. The key and written rights clarification are missing. API-Football remains a separate conditional candidate for fixture-level injuries and lineups, also pending rights clearance and key setup. No data were imported, no model features were enabled, and no coefficients changed.
