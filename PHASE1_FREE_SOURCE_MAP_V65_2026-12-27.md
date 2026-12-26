# V65 — Free-source map for the five-league model
Research date: 2026-12-27 (Europe/Istanbul, UTC+3)
Target leagues: Premier League, La Liga, Bundesliga, Serie A, Ligue 1
Decision: No single free source currently satisfies every required field, rights and pre-kickoff evidence gate. Use independent source adapters; do not merge provider data.

## Executive recommendation

Build a free-first source stack with separate ledgers:
1. Fixtures/results: OpenFootball (CC0) as the historical backbone; OpenLigaDB as a secondary cross-check; Football Charts free API for current/previous season Form snapshots (personal/research with attribution); open-matchday as a candidate 2026/27 multi-field feed, but non-commercial and upstream-rights constrained.
2. Match statistics: open-matchday candidate for shots, shots on target, corners, cards and selected advanced stats; Football-Data.co.uk historical CSVs for private human-led research only, not AI/bot training; existing PitchAPI evidence stays isolated and research-only until rights are clarified.
3. xG: OpenPlay shot-xG archive (CC BY 4.0 claimed by repository; upstream rights still unverified); 11footy shot-xG + lineups (CC BY-NC 4.0, non-commercial only); XGMind remains separate with unresolved provenance/rights; Understat has the required shot-level fields but was observed serving a maintenance page in Nov 2026, and has no official API. open-matchday's xG enrichment is promising but its documentation describes fields rolling out and does not prove full shot-level availability.
4. Lineups: StatsBomb Open Data includes lineups only for selected competitions/seasons; 11footy includes lineups historically but CC BY-NC and not proven as a timestamped pre-match feed; open-matchday player box scores are post-match outputs, not confirmed pre-match XI evidence. No fully rights-cleared free live confirmed-XI source for all five leagues has been verified.
5. Injuries/suspensions: withqwerty/availability-data covers all five leagues historically/current season from Transfermarkt and has injured/suspended matchday statuses, but is weekly, retrospective, crowd-sourced and does not prove what was known before kickoff. No fully rights-cleared free, structured, point-in-time injury feed for all five leagues has been verified.
6. Odds: Football-Data.co.uk provides historical odds and match data but explicitly limits use to private individuals and excludes commercial or data-training products using bots/scrapers/AI. open-matchday lists current/opening odds but is non-commercial and inherits upstream terms. Neither should be used for automated production locks until the intended use and rights are cleared.

## Source-by-source matrix

| Source | Free fields / coverage | Rights and limitations | V65 classification |
|---|---|---|---|
| OpenFootball football.json | CC0 fixtures/results for all five leagues; extensive historical seasons; daily generated current season | Public domain/CC0; upstream Football.TXT update cadence is not necessarily daily; no xG, lineups, injuries or odds | APPROVED candidate for Form fixtures/results, subject to repo validation |
| OpenLigaDB | Fixtures/results/standings and scores | ODbL 1.0; attribution/share-alike obligations; community entered; no immutable pre-match snapshots | Secondary reconciliation only |
| Football Charts free API | Current + previous season fixtures, results, tables, goal minutes and model probabilities; 25 requests/day without key, 200/day with free email key | Personal/research with attribution; no free odds, no xG API, no lineups/injuries; no raw redistribution assumed | Form-only candidate; existing adapter awaits user-owned API secret |
| open-matchday | 2026/27 five leagues; fixtures/results, shots, SOT, corners, cards, xG/xGOT/xA enrichment, player box scores and odds files; no key; daily build | Its README says informational/research/non-commercial only; upstream terms remain applicable; data merged from OpenLigaDB, fixturedownload, ESPN, football-data.co.uk, Soccerway, FotMob and Flashscore; some advanced fields are rolling out; once-daily UTC refresh is not a pre-match snapshot | HIGH-PRIORITY RESEARCH CANDIDATE; do not promote until inspect exact rows, provenance, per-field coverage and rights |
| OpenPlay | Five-league shot-level xG archive through 2025/26 | Repository claims CC BY 4.0; underlying WhoScored/Opta source rights are not settled; release checksum asset still needs independent verification | Research-only; independent pipeline |
| 11footy | Five top European leagues; historical matches, events, shot-level xG, lineups and stats since 2001 | CC BY-NC 4.0; non-commercial only; rebuilt after rounds; not a point-in-time pre-match snapshot | Non-commercial research-only; separate from XGMind/OpenPlay |
| XGMind | Existing collected xG history and shot-level data | 7,684 records; 917 foreign competitions quarantined; upstream rights and record-level captured-at timestamps unresolved | Separate research-only pipeline; not production-approved |
| Understat | Shot-level xG; situations include OpenPlay, FromCorner, SetPiece, DirectFreekick, Penalty; team xG/xGA and npxG/npxGA; five leagues from 2014/15 | No official API; website is scraped; model is black box; 1–2 day lag; source audit observed maintenance page in Nov 2026 | Useful alternative only if service returns and terms/rights are cleared; currently UNAVAILABLE/UNVERIFIED |
| StatsBomb Open Data | JSON events and lineups for selected competitions/seasons | Not complete coverage of all five league seasons; attribution and logo required for published analysis; research-oriented terms | Historical event/lineup benchmark only |
| withqwerty/availability-data | Five target leagues plus Portugal, 2015–2025; injured, suspended, starting, bench, national team etc. | Weekly Transfermarkt-derived, retrospective; crowd-sourced source inconsistencies; no explicit data license grant in repo README | Historical feature research only; not pre-match evidence |
| Football-Data.co.uk | 32 seasons results; up to 27 seasons odds and stats, including five target leagues | Explicitly private-individual use only; not commercial or automated AI/bot/scraper data-training use | Manual private historical QA only; exclude automated model training/production unless permission changes |
| API-Football | Injury endpoint updated every four hours; endpoint documents injured/suspended/questionable states | API key required; free plan coverage for 2026/27 and betting/model training rights not confirmed; terms may require rightsholder licenses | Do not rely on it for free production |
| football-data.org | Fixtures/results/tables/squads; selected competition coverage; free tier rate-limited | Free tier does not establish full five-league lineups/injuries or point-in-time data; terms/use for betting model not confirmed | Fixture/results cross-check only |

## Exact field gaps

### xG
- Understat is the closest documented free shot-level schema: shot xG, shot situation, team xG/xGA, npxG/npxGA. Current service availability failed in the cited Nov 2026 check; it has no official API.
- OpenPlay and 11footy both have shot-level xG, but keep each provider in its own pipeline. 11footy is CC BY-NC. OpenPlay's upstream WhoScored/Opta rights need settlement.
- open-matchday lists match-level xG/xGOT/xA as enrichment fields, but the documentation does not establish complete shot-level xG or full five-league population.
- Never substitute one provider's xG for another or blend provider totals.

### Lineups
- Public historical lineups are not equivalent to confirmed pre-kickoff lineups.
- StatsBomb/11footy/OpenMatchday player outputs do not by themselves prove the XI was available before kickoff.
- Only a captured source payload with observed_at, provider publication time (if provided), kickoff time and hash can be eligible for a prospective lock.

### Injuries
- Transfermarkt-derived historical availability can support retrospective research, not a claim that a particular injury was known at the prediction lock time.
- Keep injury, suspension, questionable, illness, national duty, not selected and unknown as separate statuses.
- Absence from a squad must never be automatically coded as injured.

### Odds
- Historical odds may be useful for a private retrospective benchmark, but Football-Data.co.uk explicitly prohibits automated AI/data-training use under its current notice.
- Current odds scraped into a daily file do not constitute a verified historical opening-to-closing movement series unless snapshots and collection timestamps are preserved.
- Odds provider and bookmaker data remain independent from match stats.

## Required technical acceptance tests before adding any source

1. Pin source repository commit/release and record source URL, license URL, capture timestamp and file SHA-256.
2. Confirm all five league codes and 2026/27 season coverage independently.
3. Compare fixture IDs/teams/dates to official fixture lists; resolve teams only through source-scoped exact aliases.
4. Calculate non-null coverage by league, round, field and match; report missing separately from zero.
5. For xG: reconcile shot rows to match-level xG, separately sum penalty/non-penalty and open-play/set-piece; do not cross-provider reconcile as if models are identical.
6. For lineup/injury: inspect raw payloads and prove publication/observation time precedes kickoff; retrospective files cannot count.
7. For odds: retain bookmaker, market, selection, decimal price, captured_at and opening/current/closing meaning.
8. Store each provider in its own append-only namespace; never mix XGMind, 11footy, OpenPlay, Understat or open-matchday.
9. Run regression tests and create a report; do not count data toward 100 locks until rights, timestamp, fixture identity and hash checks all pass.

## Official/public references

- OpenFootball (CC0): https://github.com/openfootball/football.json
- OpenLigaDB: https://openligadb.de/en/terms-of-use ; https://openleaguedb.net/en/license
- Football Charts free source comparison and API: https://www.football-charts.com/free-football-data ; https://www.football-charts.com/developers
- open-matchday repository: https://github.com/oladeeayo/open-matchday
- OpenPlay: use the exact repository URL already recorded in the project's existing source registry; this report does not introduce a new repository identity.
- 11footy dataset: https://github.com/fm-devlab/11footy-dataset
- Understat field/method audit: https://github.com/withqwerty/football-docs/blob/main/docs/free-sources/understat.md
- StatsBomb Open Data: https://github.com/hudl/open-data
- Availability data: https://github.com/withqwerty/availability-data
- Football-Data.co.uk: https://www.football-data.co.uk/data.php
- API-Football injuries docs: https://www.api-football.com/documentation-v3
- football-data.org policies: https://docs.football-data.org/general/v4/policies.html

## Final V65 decision

No free provider has been identified that simultaneously supplies all five leagues, complete xG/shot-xG, confirmed lineups, injuries, odds, historical point-in-time snapshots and explicit rights for automated betting-model training.

Proceed with OpenFootball + the existing Football Charts Form-only path for results/Form; test open-matchday as a separate 2026/27 research feed; preserve OpenPlay, 11footy and XGMind as isolated xG tracks; use StatsBomb only where coverage exists; treat Transfermarkt-derived availability as retrospective research; and keep live confirmed XI/injury coverage as an explicit unresolved gap.

Phase 1 remains HOLD until all required gates are actually evidenced. This report does not authorize Phase 2.
