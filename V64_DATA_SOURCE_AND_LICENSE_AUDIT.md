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
