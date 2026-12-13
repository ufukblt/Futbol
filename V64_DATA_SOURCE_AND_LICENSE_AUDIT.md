# V64 Data Source and License Audit

Status date: 2026-12-13. This report preserves the distinction between source availability, open licensing and permission for commercial/model use.

| Source | Available fields / role | License or use status | V64 decision |
|---|---|---|---|
| OpenFootball football.json | Fixtures and results; independent cross-check | CC0/public-domain declaration in project metadata | Eligible for independent fixture/result checks, subject to freshness; no xG/lineup/odds |
| Open-Matchday | Fixtures, results and selected match statistics | Attribution; non-commercial compilation and underlying provider rights | Private non-commercial research only; not cleared for commercial feed or raw redistribution |
| ESPN public endpoints | Fixtures/results and selected match statistics | No blanket open dataset license verified | Operational cross-check only; no assumption of redistribution rights |
| StatsBomb Open Data | Selected historical event/shot data | Open-data terms require attribution; selected seasons/competitions | Research use where coverage applies; not a current complete 2026/27 five-league feed |
| XGMind | Historical xG dataset | CC BY 4.0; source is lagged (30-day lag described in source audit) | Independent research challenger only; not matchday live input |
| 11footy | Historical match/player/shot xG data | CC BY-NC 4.0 | Non-commercial research only; never merge into XGMind source rows |
| football-data.co.uk | Historical results/statistics/odds | Personal/academic use restrictions; no commercial/AI training use per published policy | Not automated production input |
| Understat, FBref, FotMob, SofaScore, WhoScored, Transfermarkt | Potential stats/xG/lineup context | Automated extraction and model-use rights not verified | Scraping excluded |
| StrikerAPI | Potential player/team/statistics feed | Account/private key and provider terms required; free quota is not an open license | Disabled until owner credentials and terms review |
| PitchAPI | Potential xG/statistics | Intended-use restrictions need written clarification | Excluded from betting-oriented pipeline pending permission |
| Odds feeds | Timestamped market data | No fully verified free/open five-league source with suitable redistribution/model-use terms | Odds and EV remain UNKNOWN |

No source is promoted based only on free access. Provider-specific terms and underlying data rights remain controlling. No restricted dataset is committed in raw form by this V64 work.


## Expanded V64 provider and rights review (2026-12-13)

| Provider | Scope / fields | Freshness and access | Rights and operational decision |
|---|---|---|---|
| StatsBomb Open Data | Selected competition-season JSON; events, lineups and shot xG. Not all five leagues/seasons. | Static historical files; no live public API or request quota. | Public Data User Agreement is research-oriented. Commercial use and redistribution are not cleared; model-training permission is not explicit. Research-only. |
| XGMind public archive | European competition match xG/xGA; no verified shot-level xG or npxG in published match archive schema. | Public archive described as 30-day lagged, mirrored daily; CSV/Parquet, not live. | Repository declares CC BY 4.0. Pin release, attribute and review upstream rights. Historical challenger only. |
| XGMind live / QiuXiaoCe | Five-league coverage and endpoint fields not independently verified. | API key; 500 trial credits advertised, endpoint costs and ongoing quota unknown. | Live API terms, commercial use, training, redistribution and automation not verified. Blocked pending key, docs and real payload. |
| 11footy | Five leagues; tracked shot xG and is_penalty; SQLite/CSV archive. | Rebuilt after rounds; release time does not prove record existed before a past forecast cutoff. No official API. | CC BY-NC 4.0. Non-commercial research only; not commercial production. |
| OpenPlay | PL 4,556/4,560; La Liga 4,559/4,560; Serie A 4,549/4,561; Bundesliga 3,670/3,672; Ligue 1 4,229/4,236 event matches. Shot-level xG. | Static v0.1.0 preview, seasons 2014/15–2025/26; no 2026/27/live feed. | Data CC BY 4.0; credit openplay (Noah Bair). Historical research candidate; check upstream data rights. |
| StrikerAPI | Top-five competitions advertised; actual endpoint coverage must be measured by league/season/fixture. | Odds hourly for next four days; other data daily around 06:00 Eastern. 500 free credits/month; 60 req/min, reduced to 10 req/min below 100 credits. | Own-model training/backtesting and derived commercial products allowed while account open. Raw feed/dataset and bulk odds redistribution prohibited. Private controlled probe candidate. |
| PitchAPI | Broad coverage advertised; event-level five-league coverage unproven. | Keyed REST API; quota depends on plan. | Provider warns it is not a licensed betting integration feed. No betting production until written clearance. |
| API-Football | Fixtures, lineups, injuries, statistics and pre-match odds endpoints; actual field coverage varies. | Free 100 requests/day; available seasons limited. | Subscription API, not open data. Model training and commercial/storage rights require intended-use review. |
| OddsRelay | Soccer odds and historical opening/closing; exact coverage per target league/bookmaker must be sampled. | History from 2026-10-17 UK & Ireland and 2026-11-16 in other listed regions; daily archive through prior UTC day. 14-day trial, 50,000 tokens. | Self-serve Starter/Pro are personal-use only. Any business use, including in-house, requires Enterprise. Not business-production eligible without Enterprise. |

### Security and access
Secrets must be configured only in GitHub Actions Secrets or private environment variables: STRIKERAPI_API_KEY, PITCHAPI_API_KEY, API_FOOTBALL_KEY, XGMIND_API_KEY, ODDSRELAY_KEY. Never print keys or request headers. Public Actions summaries may expose sanitized counts/status only. Raw payloads and restricted derived data must not be committed or uploaded as public artifacts.

### Phase 2 decision
Provider inventory and initial rights screening are implemented. Live connections, real payloads, five-league coverage and private retention are not verified in this execution. No provider is promoted to production. Written clarification remains required for XGMind live API and PitchAPI betting-use rights.

Sources: https://github.com/statsbomb/open-data ; https://github.com/ddzyx/xgmind-football-xg-dataset ; https://github.com/fm-devlab/11footy-dataset ; https://github.com/nlbair/openplay ; https://strikerapi.com/docs/timing-and-rights ; https://strikerapi.com/docs/usage-rights ; https://www.api-football.com/pricing ; https://www.api-football.com/terms ; https://oddsrelay.io/pricing ; https://oddsrelay.io/docs/guides/historical-odds ; https://oddsrelay.io/terms


## Addendum — authoritative provider terms recheck (2026-12-13)

This addendum supersedes older summaries where they conflict.

### PitchAPI: separate API data-use terms from betting-feed status
- Terms of Use last updated 29 Nov 2026 state that API outputs may be used for commercial products, internal tools, research, publishing and redistribution; PitchAPI itself states no field-of-use restriction.
- Product documentation separately states PitchAPI is **not a licensed feed for broadcast or betting integration**. It is therefore a strong candidate for private internal research/model probing, but must not be presented or used as a licensed sportsbook/betting integration feed. Obtain written clarification if intended deployment constitutes betting integration.
- Official product docs advertise 77 competitions, all 44 endpoints on Free, 15,000 requests/day, 600 requests/minute and 60 requests/minute on live snapshot. Free covers current and previous seasons; Pro adds archive to 2021, streaming/webhooks; Data adds bulk exports. Five target league IDs and actual endpoint payload coverage still require live proof.
- PitchAPI disclaims ownership over third-party competition data included in its responses; no exclusive league rights are granted.
- Sources: https://pitchapi.dev/terms ; https://pitchapi.dev/docs ; https://pitchapi.dev/football-data-api ; https://pitchapi.dev/pricing

### XGMind public archive update
- Repository README now reports 25,494 completed fixtures with non-null home/away xG and latest automated sync 2026-12-09 20:30 UTC. Open distribution is delayed by 30 days; QiuXiaoCe live API advertises 500 trial credits.
- Public archive documents match-level xG/xGA and match technical statistics. It does not establish shot-level xG or penalty/npxG fields.
- Repository and Harvard Dataverse catalogue state CC BY 4.0. Pin exact release and preserve attribution.
- Sources: https://github.com/ddzyx/xgmind-football-xg-dataset ; https://doi.org/10.7910/DVN/IJ84J8

### OpenPlay and 11footy update
- OpenPlay v0.1.0 preview documents 26,536 matches with events, 669,404 shots with xG, and 2014/15–2025/26 scope; data CC BY 4.0, credit "openplay (Noah Bair)". No 2026/27 live feed. Review upstream data provenance before commercial use.
- 11footy documents the five top European leagues, events, shots with xG, lineups and stats; rebuilt after each round. CC BY-NC 4.0 means non-commercial use only; round build time is not per-record pre-kickoff proof.
- Sources: https://github.com/nlbair/openplay ; https://github.com/nlbair/openplay/releases ; https://github.com/fm-devlab/11footy-dataset

### OddsRelay and StrikerAPI
- OddsRelay Terms effective 27 Oct 2026 define Starter/Pro as personal use; any Business, including internal use, requires Enterprise. Historical archive starts 17 Oct 2026 UK & Ireland and 16 Nov 2026 in other listed regions, appended overnight through prior UTC day.
- StrikerAPI permits storage, own-model training/backtesting and commercial derived products while account remains open; raw feed/dataset and raw/bulk odds redistribution are prohibited. It provides no record-level revision history and no SLA.
- Sources: https://oddsrelay.io/terms ; https://oddsrelay.io/docs/guides/historical-odds ; https://strikerapi.com/docs/usage-rights ; https://strikerapi.com/docs/timing-and-rights


## Superseding deep-source research addendum — 2026-12-13

See `V64_DEEP_SOURCE_RESEARCH_2026-12-13.md` for the complete field-by-field comparison, provider economics, live probe protocol and citations.

- PitchAPI Terms were updated 11 Dec 2026, not 29 Nov as stated in the earlier addendum. The current terms allow broad API output use, including internal/commercial use, but the product docs still say it is not a licensed betting-integration feed and that it does not grant third-party league rights. The current decision is conditional HOLD for betting-model integration pending written intended-use clarification, not a blanket assumption that API output is either prohibited or fully cleared.
- OpenFootAPI was added to the inventory: free Starter offers fixtures/results/standings; Developer is $14/month and adds top-five xG/shot maps and confirmed lineups. Docs say xG/shot maps are source-dependent and may return feature_not_available. Its terms permit internal model training and retention but explicitly preserve upstream source licenses and require source/license metadata to be carried through.
- StrikerAPI endpoint docs were inspected directly: list_games 2 credits with league/knockout stage filter; get_events 10 credits with xg_point_in_time, shot, card and corner event fields; get_lineups 5; get_availability 5; get_team_stats 5 and explicitly includes league and cup stages together. Therefore get_team_stats is not accepted as a league-only xG input.
- StrikerAPI 500-credit monthly free allowance is insufficient for five target fixtures (one per league) each using five previous matches for both teams when histories are disjoint: 50 get_events calls ×10 = 500, plus five league schedule calls ×2 = 10. Four prior games per side would fit at about 410 credits but does not meet the five-match xG completeness gate; odds/lineup/availability calls are additional.
- StrikerAPI xg_point_in_time controls the xG model's season training basis; it does not itself prove when a historical provider record was first captured. Its docs say record-level revision history is not kept. V64 must capture its own pre-kickoff source snapshots and hashes for genuine prospective locks.
- API-Football's free tier is 100 requests/day; its official docs list lineups only 20–40 minutes pre-match where competition coverage supports them, injuries updated around every four hours, and fixture statistics such as corners/cards/shots. Its terms say third-party rights are not granted and betting platform use may require additional rights; no xG shot-level guarantee was found in the official fixture-statistics field list.
- OddsRelay's current Terms effective 27 Oct 2026 require an Enterprise Order for any Business use, including internal business research/models; self-serve paid plans are personal-use only. StrikerAPI remains the better private model-data candidate under its current terms, subject to its account and raw-feed restrictions.
- Open-Matchday's own README explicitly labels the compilation non-commercial and states upstream provider rights remain separate. OpenFootball CC0 remains eligible as a license-clean cross-check only when the individual season file content is fresh; daily mirror build is not proof of daily upstream updates.
- OpenPlay CC BY 4.0 is the strongest broad historical shot-xG challenger in this review (26,536 event matches; 669,404 shots; through 2025/26). 11footy covers the five leagues with shots, xG, lineups and stats but is CC BY-NC 4.0 and therefore non-commercial only.

Current status remains: source documentation and rights review updated; no live provider API payloads were fetched in this run; no provider promoted to production.
- StrikerAPI Data Atlas recheck: fixtures/results Available, but lineups/box scores, match events, shot xG and odds are explicitly marked Partial. Five-league shot xG is broadly present from 2013/14 with documented competition/season completeness exceptions; daily odds are only one or two books per match since 2024/25, while the deeper archive has 6–8 books in most competitions. Coverage is not freshness: the separate provider data-status endpoint must be checked for each snapshot. See `V64_DEEP_SOURCE_RESEARCH_2026-12-13.md` §9.


## Direct Open-Matchday upstream freshness check — 2026-12-13

The provider's `build_summary.json` was directly inspected (generated 2026-12-12 14:19:45 UTC). Its current 2026/27 result CSVs have latest dates: Premier League 6 Dec; La Liga, Bundesliga, Serie A and Ligue 1 11 Dec. Direct inspection found no 12 Dec result rows, although the fixture CSVs list 12 Dec matches. Thus the V64 13 Dec 06:56 UTC download is a fresh retrieval of stale/incomplete upstream result content. The 21 overdue unresolved fixtures across all five leagues are confirmed at source, not just a local normalization issue.

The feature-branch collector now captures the upstream build-summary timestamp, SHA-256, freshness status and per-league latest result dates. The lock runner verifies these fields and checks that normalized latest-result dates match the upstream manifest. Retrieval timestamp and upstream content timestamp are separate evidence fields.
