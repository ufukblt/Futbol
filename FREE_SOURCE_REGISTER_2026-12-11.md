# Free football data source register — 2026-12-11

## Primary new source: Soccer Data API (free plan)

Official pages checked 2026-12-11:
- Pricing: https://soccer-data.co/pricing
- Terms: https://soccer-data.co/terms
- Coverage: https://soccer-data.co/docs/concepts/coverage
- Stats: https://soccer-data.co/docs/reference/matches/stats
- Lineups: https://soccer-data.co/docs/reference/matches/lineups
- Team absences: https://soccer-data.co/docs/reference/teams/injuries
- Referee: https://soccer-data.co/docs/reference/matches/referee
- Odds: https://soccer-data.co/docs/reference/odds/prematch

The Free plan is documented as $0, 50 requests/day, 10/minute, current season only, all stats endpoints, and 5-minute live cache. Terms say a new account starts on Free. The current pricing page rendering did not show the Free row in its visible plan table, so the effective quota and access must be confirmed from the account usage endpoint/response headers after key creation. Do not assume the free allowance until verified in a real API response.

Coverage pages updated 2026-12-07 report 2026/27 match xG, team stats and lineups at 100% for the five target leagues:
- Premier League: https://soccer-data.co/competitions/premier-league
- LaLiga: https://soccer-data.co/competitions/laliga
- Bundesliga: https://soccer-data.co/competitions/bundesliga
- Serie A: https://soccer-data.co/competitions/serie-a
- Ligue 1: https://soccer-data.co/competitions/ligue-1

Available fields/endpoints:
- Match stats: xG, non-penalty xG, big chances, shots, shots on target, corners, cards and other team stats.
- Lineups: predicted vs official vs played are explicitly distinguished; `confirmed=true` is required before treating an XI as confirmed.
- Team absences: injuries and suspensions with active status, competition scope and estimated return.
- Referee: assigned referee and career games/yellow/red-card totals.
- Opening/closing odds: paid Pro/Business only. Free plan has no odds.

Cautions:
- Coverage percentages are provider-published and need to be independently sampled before use.
- A missing stats response or null xG stays null; no zero fill.
- Injury and return dates are provider-reported and may be estimates.
- Lineups may be predicted, official or played; preserve the provider's `confirmed` and `type` fields.
- Terms permit caching/storing while the account is active, but prohibit reselling, sublicensing or redistributing the raw data as a dataset/feed. Keep raw snapshots private and never commit them to this public repository.
- API key must remain in a private environment variable; never commit it or put it in browser code.

A local/private collector was added as `soccer_data_collector.py`. It has two modes:
- `--mode stats`: current-season match index plus historical match-stat/xG backfill, up to 30 detail calls after competition/index calls; 45-call local ceiling leaves a five-call margin under the documented 50/day plan.
- `--mode prematch`: fixtures in the next 72 hours, lineups, team absences and referee data, also under a local 45-call ceiling.

The collector stores raw responses and SHA-256 locally, never stores the API key, and preserves nulls. It is not integrated into the public scheduled workflow because raw provider data must remain private. It cannot be run until a key is installed in a private runner.

## Secondary free sources

### Football API complimentary key
- https://footballapi.org/key
- https://footballapi.org/documentation/match-stats
- Free key: current-season Premier League only, 50 calls/day, 10/minute.
- Match stats include xG, shots, shots on target, big chances, cards, corners and more.
- Useful as an independent Premier League cross-check only; it does not close the other four leagues.
- Keep separate from Soccer Data; do not merge provider values before agreement tests.

### XG Mind archive
- https://github.com/ddzyx/xgmind-football-xg-dataset
- CC BY 4.0 with attribution; open distribution has a 30-day lag.
- Historical/research-only. Current-season filter and league/team contamination guards already exist.
- Never treat it as fresh pre-match xG or import until exact fixture/date/score reconciliation is complete.

### StatsBomb Open Data
- https://github.com/hudl/open-data
- Free event-level data and shot xG for selected competitions/seasons, not full current coverage for all five leagues.
- Useful for historical model research and independent calibration, not a complete 2026/27 match feed. Attribute StatsBomb as requested by the source.

### Open-Matchday
- https://github.com/oladeeayo/open-matchday
- Daily fixtures/results/goal minutes and some shots, cards, fouls and corners. It explicitly does not provide xG, lineups, injuries or odds.
- The repository describes its compilation as informational/non-commercial and warns provider rights remain applicable. Keep it for fixture/result reconciliation, not unrestricted commercial reuse.

### Understat / FBref / football-data.co.uk
- Understat has free top-league xG views/exports but no official API and no clearly verified open data licence; do not build an automated scraper or assume model-training rights.
- FBref no longer supplies xG in its current public tables.
- football-data.co.uk data-use terms restrict bot/scraper/AI data-training products; do not use it as a model-training feed.

## Current uncovered fields and decision

| Field | Best identified free route | Decision |
|---|---|---|
| 2026/27 match xG | Soccer Data Free API (if account confirms Free endpoint access) | Candidate primary; compare to canonical xGTables before model use |
| Big chances / shots / SOT | Soccer Data Free API; Football API free for PL only | Candidate primary; nulls retained |
| Official lineups | Soccer Data Free API | Candidate; require confirmed=true |
| Injuries / suspensions | Soccer Data team-absences endpoint | Candidate; verify coverage and freshness |
| Referee / career cards | Soccer Data referee endpoint; Football API free PL | Candidate; preserve source totals |
| Opening/closing odds | Soccer Data Pro/Business only; no verified complete free alternative | Unfilled; never invent or scrape |
| Player rotation / motivation | No dependable free structured source identified | Qualitative only, sourced per match; do not encode as fact |
| Travel/rest | Calculate only from verified fixtures, kickoff timestamps and venue coordinates | Can be derived with provenance; venue/travel coordinates still need validation |

## Next verification sequence

1. Obtain a Soccer Data API key on a Free account and confirm actual quota/access via response headers and `/v1/usage` (do not put the key in this public repo).
2. Run `soccer_data_collector.py --mode stats` in a private runner; verify five-league season IDs, request quota, response schemas, and actual coverage.
3. Run the private match reconciliation against the 529-row canonical workbook using exact league/date/home/away/full-time score keys.
4. Report source overlap, xG absolute/signed differences by league, missingness, duplicates and score conflicts. Do not replace canonical xG until agreement and chronological validation pass.
5. Run `--mode prematch` for a separate event-specific lineup/absence/referee snapshot. Freeze only timestamped pre-kickoff values.
6. Keep odds marked unavailable unless a genuinely free, legally reusable, timestamped opening/closing source is found.
