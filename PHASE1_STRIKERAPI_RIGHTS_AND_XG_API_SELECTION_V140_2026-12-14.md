# V140 — StrikerAPI rights re-audit and API source selection
Audit date: 2026-12-14
Phase 1 remains ACTIVE / HOLD.

## Finding
StrikerAPI's current official usage-rights page explicitly allows storing retrieved data while the account remains open, deriving values, research, backtesting and training the user's own models. It also explicitly permits commercial apps and selling/displaying derived forecasts/probabilities, including betting research and publishing predictions, subject to local gambling laws. These permissions apply to the free plan and paid plans. Raw dataset/feed/API redistribution and building a competing data service remain prohibited.

Official references:
- https://strikerapi.com/docs/usage-rights
- https://strikerapi.com/docs/timing-and-rights
- https://strikerapi.com/
- https://strikerapi.com/docs

## Coverage and access
- Five target leagues are listed: Premier League, La Liga, Serie A, Bundesliga, Ligue 1.
- 33 REST/MCP tools; events, shot locations, lineups, box scores, results and provider xG.
- xG is calculated by StrikerAPI's own shot-location model, fitted on each league's shots.
- Free tier: 500 credits/month, no card; endpoints cost 1–25 credits; 60 requests/minute, reduced to 10/minute if credit balance falls below 100.
- Data updated daily; no live in-match feed.
- No authenticated key or response connected yet; daily refresh claim and timestamp semantics must be checked on actual payloads.

## Decision
Register StrikerAPI as a rights-cleared independent xG/API track for internal training, backtesting and derived commercial predictions, subject to its terms. Do not make it the only xG source. Preserve it separately from PitchAPI, XGMind, 11footy and OpenPlay. Do not redistribute raw data. The free quota is a validation allowance, not enough to assume a full historical backfill.

## Next technical sequence
1. Obtain a free API key through the provider's official account flow; no key is assumed or generated here.
2. Use the 500 monthly credits to test one match per league and determine exact credit cost for fixtures, events, shot data, xG and lineup endpoints.
3. Save raw JSON privately with provider fixture/player IDs, retrieved_at_utc, provider updated_at (if exposed), kickoff_utc and SHA-256.
4. Check each xG shot's minute, location, team side, penalties, own goals and shootout flags; compute team xG sums independently and compare to provider match totals.
5. Keep completed-match xG as historical data only. Pre-match feature snapshots must be retrieved before kickoff and cannot contain future events.
6. Run league-by-league parity against PitchAPI and OpenPlay; do not blend model coefficients.

## Other source decisions carried forward
- Footiqo free Big Five 2025/26: high-priority file candidate, but exact free-file ML permission and file receipt remain pending.
- OpenPlay: strong historical shot-level benchmark; CC BY 4.0 stated, upstream WhoScored provenance still needs clarification.
- xGstats: no automated ingestion due site terms prohibiting scraping/copying; manual isolated-value cross-check only.
- Sports Data Vault: conditional internal research candidate; upstream rights unresolved.

No key, live payload, raw dataset, or synthetic snapshot has been created. No model coefficient changed. Phase 1 remains open.