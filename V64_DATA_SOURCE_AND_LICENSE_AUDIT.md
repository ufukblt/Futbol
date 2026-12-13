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
| StrikerAPI | Player/team/statistics and odds-history REST/MCP endpoints; 31 tools advertised, top-five coverage must be measured per field/season | 500 free credits/month; 60 req/min, reduced to 10 req/min below 100 credits; REST POST /v1/{tool} | Private controlled probe candidate; derived outputs/model training allowed while account open, raw feed and bulk odds redistribution prohibited |
| PitchAPI | Shot-level xG/xGOT, lineups, events and analytics | Terms last updated 2026-11-29 generally allow API-output use/redistribution; official product comparison says it is not a licensed feed for broadcast or betting integration. Underlying competition rights are not granted. | Private internal research probe only; no betting/broadcast integration without written clarification |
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
| PitchAPI | 77 leagues advertised; five-league fixture-level coverage remains unproven. | Keyed REST API; Free: 15,000/day, 600/min, live snapshot 60/min; current and previous season. | General API-output use is allowed by Terms, but the official comparison page says it is not a licensed broadcast/betting integration feed; no third-party competition rights are granted. Private internal research probe only pending written clarification. |
| API-Football | Fixtures, lineups, injuries, statistics and pre-match odds endpoints; actual field coverage varies. | Free 100 requests/day; available seasons limited. | Subscription API, not open data. Model training and commercial/storage rights require intended-use review. |
| OddsRelay | Soccer odds and historical opening/closing; exact coverage per target league/bookmaker must be sampled. | History from 2026-10-17 UK & Ireland and 2026-11-16 in other listed regions; daily archive through prior UTC day. 14-day trial, 50,000 tokens. | Self-serve Starter/Pro are personal-use only. Any business use, including in-house, requires Enterprise. Not business-production eligible without Enterprise. |

### Security and access
Secrets must be configured only in GitHub Actions Secrets or private environment variables: STRIKERAPI_API_KEY, PITCHAPI_API_KEY, API_FOOTBALL_KEY, XGMIND_API_KEY, ODDSRELAY_KEY. Never print keys or request headers. Public Actions summaries may expose sanitized counts/status only. Raw payloads and restricted derived data must not be committed or uploaded as public artifacts.

### Phase 2 decision
Provider inventory and initial rights screening are implemented. Live connections, real payloads, five-league coverage and private retention are not verified in this execution. No provider is promoted to production. Written clarification remains required for XGMind live API and PitchAPI betting/broadcast feed status; underlying competition-data rights remain separate for PitchAPI.

Sources: https://github.com/statsbomb/open-data ; https://github.com/ddzyx/xgmind-football-xg-dataset ; https://github.com/fm-devlab/11footy-dataset ; https://github.com/nlbair/openplay ; https://strikerapi.com/docs/timing-and-rights ; https://strikerapi.com/docs/usage-rights ; https://www.api-football.com/pricing ; https://www.api-football.com/terms ; https://oddsrelay.io/pricing ; https://oddsrelay.io/docs/guides/historical-odds ; https://oddsrelay.io/terms


## Addendum — authoritative provider terms recheck (2026-12-13)

This addendum supersedes older summaries where they conflict.

### PitchAPI: general API-output permission versus betting-feed licensing
- Terms of Use last updated 29 Nov 2026 state that API outputs may be used for commercial products, internal tools, research, publishing and redistribution; the Terms say there is no general field-of-use restriction.
- The official product comparison page separately says PitchAPI is not a licensed feed for broadcast or betting integration. Treat this as a specific deployment restriction/qualification despite the general output-use language in the Terms. Keep the API as a private internal research/model probe only; obtain written clarification before any betting/broadcast integration.
- Official product docs advertise 77 competitions, all 44 endpoints on Free, 15,000 requests/day, 600 requests/minute and 60 requests/minute on live snapshot. Free covers current and previous seasons; Pro adds archive to 2021, streaming/webhooks; Data adds bulk exports. Five target league IDs and actual endpoint payload coverage still require live proof.
- PitchAPI disclaims ownership over third-party competition data included in its responses; no exclusive league rights are granted. General API-output permission is not a third-party rights grant or a betting/broadcast feed licence.
- Sources: https://pitchapi.dev/terms ; https://pitchapi.dev/docs ; https://pitchapi.dev/football-data-api ; https://pitchapi.dev/pricing ; https://pitchapi.dev/compare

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


### Phase 2 coverage-report semantics

The Phase 2 quality report counts only populated, in-scope values toward coverage; numeric zero and boolean false remain valid observed values, while NULL/empty values do not. It reports overall verified coverage separately from verified-pre-kickoff coverage and uses collection time (not event time) for freshness. Observations for fixture IDs outside the supplied league denominator cannot inflate coverage. An unknown denominator remains null rather than zero.

### Adapter request pacing

The generic StrikerAPI adapter now paces at 6 seconds per request (10/minute), the conservative rate applicable when the account balance falls below 100 credits. PitchAPI is paced at 1 second per request (60/minute), matching its more restrictive live-snapshot rate rather than the higher general API ceiling. These are per-process pacing guards, not a substitute for account-level credit/quota accounting or live response headers.

The StrikerAPI adapter uses the documented REST form POST /v1/{tool} with x-api-key and JSON Content-Type; tool names are restricted to safe lowercase identifiers. HTTP 429 handling honors numeric or HTTP-date Retry-After values, with bounded backoff. These controls do not bypass provider credit limits.

Each approved raw snapshot is now paired with a JSON sidecar manifest recording source ID, provider-native record ID (nullable, never fabricated), event time, collection time, kickoff, SHA-256, storage-permission approval and pre-kickoff verification status. A failed manifest write removes the partial payload so untraceable raw files are not left behind.

SnapshotStore.verify re-hashes the payload and cross-checks the persisted manifest against the in-memory snapshot identity and chronology; tampered payloads or mismatched manifests fail closed.

Raw snapshot storage is fail-closed on both a boolean approval and a non-empty permission-basis reference (for example, the exact provider retention clause or an approved internal audit record). The reference is persisted in the manifest and integrity-checked on verification.
