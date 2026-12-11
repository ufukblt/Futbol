# Free football data source register — 2026-12-11

## Excluded candidate: Soccer Data API (free tier, but not open-source)

This is a proprietary API with a free allowance, not an open-source dataset. Per the user's requirement, do not use it as a primary source or ask for an API key. The previously added collector remains isolated research code and is not part of the open-source collection workflow.

## Open-source and openly published sources

Official pages checked 2026-12-11:
- Pricing: https://soccer-data.co/pricing
- Terms: https://soccer-data.co/terms
- Coverage: https://soccer-data.co/docs/concepts/coverage
- Stats: https://soccer-data.co/docs/reference/matches/stats
- Lineups: https://soccer-data.co/docs/reference/matches/lineups
- Team absences: https://soccer-data.co/docs/reference/teams/injuries
- Referee: https://soccer-data.co/docs/reference/matches/referee
- Odds: https://soccer-data.co/docs/reference/odds/prematch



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


## Priority open-source source hierarchy and live sample (2026-12-12)

### 1. Open-Matchday — currently the broadest keyless 2026/27 statistics feed
- Repository: https://github.com/oladeeayo/open-matchday
- Five current season results CSVs were fetched and inspected directly on 2026-12-12.
- Observed rows / rows with non-null shots, shots-on-target, corners and yellow/red-card fields:
  - Premier League: 140 / 140
  - La Liga: 152 / 151
  - Bundesliga: 108 / 108
  - Serie A: 140 / 140
  - Ligue 1: 117 / 117
- These are the records in the published CSV, not the full league schedule. The source README itself says detailed shots/fouls/cards/corners appear on only about 19% of all result rows overall; the current CSV slice is a stats-covered subset and must not be mistaken for complete league coverage.
- The source explicitly provides no xG, lineups, injuries, odds or play-by-play. Daily refresh is not live; kickoff times have a fixed CET-1 convention and can be one hour off in summer. Blank fields remain unavailable.
- Its compilation is informational/non-commercial with attribution, not OSI-open data; provider rights remain with underlying providers. Use only for private non-commercial research unless legal terms are separately cleared. It is already collected by `collect_free_data.py`.

### 2. OpenFootball — public-domain independent fixtures/results
- Repository: https://github.com/openfootball/football.json
- Public-domain/CC0 data; 2026/27 latest files auto-update daily at 05:00 UTC. The repository warns upstream Football.TXT inputs may not update daily.
- Files verified and fetched from the public repository on 2026-12-12:
  - Premier League `2026-27/en.1.json`: 380 fixtures, 45 completed
  - La Liga `2026-27/es.1.json`: 380 fixtures, 64 completed
  - Bundesliga `2026-27/de.1.json`: 306 fixtures, 33 completed
  - Serie A `2026-27/it.1.json`: 380 fixtures, 50 completed
  - Ligue 1 `2026-27/fr.1.json`: 306 fixtures, 41 completed
- Added `openfootball_collector.py` and `test_openfootball_collector.py`. It stores timestamped raw files and SHA-256, normalizes fixtures/results, and explicitly prohibits automatic overwrite of canonical history.
- Added the collector to the daily snapshot workflow. It is a second fixture/result source, not a source of xG, injuries, lineups, odds or detailed match statistics.

### 3. StatsBomb Open Data — openly published event-level data, selected competitions only
- Repository: https://github.com/hudl/open-data
- JSON includes competitions/seasons, matches, event streams, lineups and selected 360 data. StatsBomb asks that research outputs identify StatsBomb and use its logo.
- Coverage is selective, not a complete current-season feed for all five leagues. Use only for historical/selected-match model research and event/xG methodology checks; do not fill missing current-season matches with it.

### 4. 11footy — rich free dataset, non-commercial licence only
- Repository: https://github.com/fm-devlab/11footy-dataset
- Advertises 115,000 matches, shots with its own xG, lineups, events and statistics; includes top five leagues since 2001.
- Licence is CC BY-NC 4.0. It is not an unrestricted open dataset for commercial reuse. Keep out of the production/redistribution path. It may be considered only for strictly private non-commercial research with attribution and licence compliance; no model import until source, update freshness and match-level reconciliation are independently audited.
- Historical 34-asama archive's 11footy source remains excluded from production because of this licence.

### 5. XG Mind — CC BY 4.0 historical xG source
- Repository: https://github.com/ddzyx/xgmind-football-xg-dataset
- Keep the already implemented strict league/team alias and 2026 season filter. The source's stated 30-day lag means it is not a reliable current pre-match feed.
- 500 rows passed the current-season league/team filter in the last recorded audit; they have not been exact-joined and score-reconciled to the 529-row canonical workbook. No xG import or exact-match claim is permitted yet.

### 6. Understat and scraped statistics sites — not accepted as open-source datasets
- Understat publishes useful shot-level xG and match team-history fields for the top five leagues, but a public website/API endpoint and a community scraper do not themselves establish an open data licence or permission for automated extraction/model training.
- Do not automate scraping or import it until terms/licensing and access permission are established.
- Same principle for FBref, FotMob, SofaScore, WhoScored and Transfermarkt: visible free web pages are not automatically open datasets or permission to scrape. No unapproved scraper will be added.

## Source-based completion status

| Missing input | Open-source/keyless source | What can actually be filled |
|---|---|---|
| Fixtures/results | OpenFootball CC0 + Open-Matchday | Independent fixture/result reconciliation; do not silently replace canonical scores |
| Shots / shots on target / corners / cards | Open-Matchday subset | Only rows with populated source values; coverage is partial and source rights non-commercial |
| xG / shot-level xG | XG Mind (30-day lag), StatsBomb selected competitions; 11footy CC BY-NC | Historical research and independent validation only until exact joins/licence checks pass |
| Confirmed lineups | StatsBomb selected matches; 11footy CC BY-NC historical | No dependable all-five current-season open source confirmed XI feed identified |
| Injuries / suspensions | 11footy includes rule-derived suspensions; official club/league announcements are case-by-case | No complete, structured, open current feed identified |
| Referee assignments and card history | No complete, verified open structured source identified | Remains missing; no invented referee fields |
| Opening/closing odds | No verified open licence source identified | Remains missing |
| Travel/rest | Derive rest only from reconciled kickoff dates; travel needs verified venue coordinates | Rest can be calculated after schedule reconciliation; distance remains blocked until venue IDs/coordinates validated |

## Actual next completion work

1. The public-domain OpenFootball collector now runs alongside Open-Matchday/ESPN in the daily workflow on the audit branch. Next QA run must pass before relying on it.
2. Add exact cross-source reconciliation of OpenFootball and Open-Matchday against ESPN and the private canonical workbook. Require league, normalized teams, date and full-time score; ambiguous team aliases remain unresolved.
3. Run Open-Matchday per-league data-availability audit and retain populated stats only where source rows match a fixture unambiguously.
4. Use XG Mind and StatsBomb only as independent xG research sources with strict exact fixture/score matching; no substitution of canonical xG.
5. Do not use the non-open Soccer Data API candidate or unlicensed website scraping for this open-source-only task.
6. Do not mark injuries, confirmed XI, referee, odds or travel distances complete without an openly licensed, timestamped source for the specific match.


## Rapid second-pass discoveries — historical xG, absences and odds (2026-12-12)

### Historical xG: OpenPlay (new candidate)
- Repository: https://github.com/nlbair/openplay
- Public release describes 26,536 matches / 41.6m events across the five major European leagues, UEFA competitions and international tournaments, seasons 2014/15–2025/26. Every shot has xG. Coverage claims for the five leagues are approximately 99.7–99.98% of matches with event data.
- This is the strongest newly identified historical shot-level xG research candidate. It stops at 2025/26; it cannot fill the 2026/27 live xG gap. Repository licence/redistribution conditions were not confirmed during this pass, so do not ingest or redistribute until the licence is inspected and attribution requirements are clear.
- Use for historical cross-validation only after exact fixture/date/team/score reconciliation and licensing review.

### Historical availability / injuries: withqwerty/availability-data (new candidate, rights unresolved)
- Repository: https://github.com/withqwerty/availability-data
- README describes player-by-player matchday status (starting, sub_in, bench, injured, suspended, national_team, not_in_squad, not_at_club) across PL, La Liga, Bundesliga, Serie A and Ligue 1, seasons 2015/16–2025/26, updated weekly from Transfermarkt.
- Raw club-season JSON contains player IDs, matchday round, status, injury detail and expected return date; current-season season 2025/26 only as described in the checked README. It does not yet document 2026/27 in the inspected text.
- The README ends with “research and analysis purposes”; no explicit data licence was found in the inspected README. Treat as rights-unresolved and do not import into production or redistribute. Could be used for research only if upstream grants permission / a clear licence is supplied.
- It records historical matchday absences, not necessarily a trustworthy pre-kickoff injury feed for future fixtures.

### Historical odds: football-data.co.uk via Pipeworx MCP pack (new candidate)
- Repo: https://github.com/pipeworx-io/mcp-football-odds-history (MIT code; upstream data remains football-data.co.uk)
- Public no-key MCP endpoint documented: https://gateway.pipeworx.io/football-odds-history/mcp
- Documents 1X2, O/U 2.5 and Asian handicap odds for 22 main European leagues back to 1993/94, with opening/closing fields where the source season has them. The source is free/keyless and requests attribution; bookmaker columns and closing-line coverage vary by season.
- Useful for historical backtest and odds feature availability checks, not a verified pre-match live odds feed. Underlying football-data.co.uk does not publish a clear open-data licence in the reviewed materials; do not redistribute raw data or treat the MIT wrapper licence as licensing the source data.

### Historical odds / bookmaker margin: TipsAudit public dataset (new candidate)
- Repo: https://github.com/tipsaudit/track-record-public
- CC BY 4.0; includes timestamped pre-kickoff prediction ledger, Pinnacle price, closing price, CLV and daily margin index. Public no-key API documented at https://tipsaudit.com/api.
- This is not a complete neutral odds archive for every fixture: rows belong to that publisher's own logged prediction track record. Use only for methodology research / margin analysis and only when a fixture is actually present. Never infer missing odds for our fixtures.

### Source boundary
- These discoveries expand the historical research pool, not the verified live input set. No historical xG/absence/odds data was written into the canonical workbook in this pass.
- Continue to prefer CC0/CC BY sources. Rights-unresolved Transfermarkt-derived data and football-data.co.uk underlying data stay quarantined until the exact permitted-use terms are established.


## Fast-track source discoveries — verified licences and field limits (2026-12-12)

### OpenPlay: promote to approved historical xG research source
- Repository: https://github.com/nlbair/openplay
- Release v0.1.0 (preview), published 2026-11-03. Data licence is explicitly CC BY 4.0; attribution: "openplay (Noah Bair)". Python package code is MIT.
- 26,536 matches with events and 669,404 shots with xG, 2014/15–2025/26. Five-league match coverage: PL 99.91%, La Liga 99.98%, Serie A 99.74%, Bundesliga 99.95%, Ligue 1 99.83%.
- Includes matches, lineups, shots, player/team match stats, cards, formations and event tables. Match/team stats include xG, npxG, big chances and detailed shot metrics. Known gaps and 58 data-issue matches are explicitly listed; exclude or flag them rather than smoothing.
- This is a strong licensed historical xG source, unlike the earlier unresolved openplay candidate. It is a snapshot, not a live feed; current data stops at 2025/26. It can backfill historical validation / historical season research after exact score/date/team joins. Do not use it as 2026/27 current match xG.
- Release and data dictionary: https://github.com/nlbair/openplay/releases/tag/data-v0.1.0 and https://github.com/nlbair/openplay/blob/main/DATA_DICTIONARY.md.

### TipsAudit: approved odds / closing-line research source, narrow fixture coverage
- Repository: https://github.com/tipsaudit/track-record-public
- Explicit CC BY 4.0. No-key public API: https://tipsaudit.com/api
- Contains timestamped pre-kickoff prediction rows, Pinnacle price and closing price, CLV and bookmaker margin, with daily immutable snapshots and SHA-256 manifest.
- This is not a full fixture odds feed: only matches in the publisher's own prediction ledger are represented. Use exact matched fixtures only for historical CLV/market benchmark experiments. Do not use publisher picks as our model labels or as an unbiased fixture sample.

### Pipeworx / football-data.co.uk: historical odds source is NOT approved for model training
- The wrapper repository code is MIT and documents keyless access to historical opening/closing odds.
- Underlying football-data.co.uk's current fair-data policy explicitly limits use to personal betting and/or academic research, manual download or at most two automated downloads per week, and says it is not intended for commercial or AI data-training projects. Therefore do not automate it for this AI model or ingest it into training/backtests. A MIT wrapper does not grant rights to underlying data.
- Policy: https://football-data.co.uk/contact.php.

### Availability Data: reject pending explicit data licence
- withqwerty/availability-data describes detailed player matchday availability/injury/suspension fields, but the README states research/analysis purpose and does not provide an explicit data licence in the inspected content. Underlying source is Transfermarkt; automated scraping is not approved. Do not ingest until explicit permission/licence is established.

## Revised immediate ingestion priorities

1. OpenPlay CC BY 4.0: historical match/team xG and shots (2014/15–2025/26), exact-join to the 529 workbook and/or historical archive; retain data_issues/known_gaps flags.
2. Open-Matchday: current-season subset of shots/cards/corners, private non-commercial only, match-level reconcile before use.
3. OpenFootball CC0: independent fixtures/results.
4. TipsAudit CC BY 4.0: exact-match subset of historical pre-kickoff/closing odds and CLV only.
5. XG Mind CC BY 4.0: lagged historical xG cross-check after exact fixture/score reconciliation.
6. No complete open and licensed current-season source identified for pre-match official XI, injuries/suspensions, referee assignments or opening/closing odds across all fixtures. These remain explicit missing fields.


### TipsAudit live free API — new current market benchmark source
- Official docs: https://tipsaudit.com/api; endpoint: https://tipsaudit.com/api/v1/predictions
- No API key or registration. Free with visible attribution ("Data: TipsAudit" or "Source: tipsaudit.com"). Data updates about every five minutes; poll each endpoint no more than once per five minutes. Follow response headers and published terms.
- Returns upcoming tracked fixtures with devigged fair odds and fair probabilities, fair_source, fair_read_at, benchmark time and status. The free endpoint does not reveal which bookmaker, selection, or value-price gap. It is a market probability baseline, not bookmaker opening/closing odds.
- Added tipsaudit_live_fair_odds_collector.py: five-league filter, UTC timestamp freshness check (12h maximum), raw-response SHA-256, explicit attribution, and fail-closed behaviour for stale source/prices. This data must remain a separate market benchmark arm, never be blended into Form/xG/Harman50 by default.
- Added tipsaudit_odds_collector.py for the CC BY 4.0 timestamped historical prediction ledger. It requires logged_before_kickoff=1, non-reversed home/away order, non-void fixture and actual logged_at before kickoff. The source's own caveat says the closing price is the last pre-kickoff price it holds and may be hours/days old. This is a limited fixture subset, not a full bookmaker feed.
- On the inspected data/latest.json snapshot generated 2026-12-11 05:40 UTC, 656 rows covered the five target leagues in the 2026 season window (PL 140, La Liga 142, Bundesliga 117, Serie A 140, Ligue 1 117). Every row had logged_before_kickoff=1; the number with a closing price was lower. The snapshot is now stale and is historical evidence only; the collector must use a fresh source snapshot before accepting upcoming fair prices.
- API live docs inspected 2026-12-12: terms, visible credit, polling limit and fields confirmed. The fetched live API example snapshot reported generated_at 2026-12-11 21:00 UTC; it is older than the collector's 12h freshness window at current retrieval, so no live prices were accepted from that stale example.
