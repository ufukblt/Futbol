# V64 xG Source Audit

## Current state
- The persisted 2026-12-12 normalized source snapshot contained zero verified populated xG/xGA observations.
- XGMind is a historical, lagged dataset; it is not suitable for a fresh pre-match snapshot at the required matchday cadence.
- 11footy supports historical shot-level research, but its CC BY-NC 4.0 terms prevent treating it as a general commercial production source.
- StatsBomb Open Data covers selected competitions/seasons, not the complete current five-league fixture universe.
- No licensed, current, automated five-league xG provider payload was retrieved in this V64 run.

## Data policy
Home/away xG and xGA remain source-specific. Penalty, non-penalty, open-play and set-piece components remain separate fields. No provider values are averaged. Missing xG remains NULL/UNKNOWN. Post-kickoff data cannot be used in a pre-match feature snapshot.

## Readiness
**NOT READY — HOLD.** No xG model promotion is authorized. The previous V32–V40 research comparisons remain retrospective research results and are not proof of a current prospective feed.


## Provider-specific xG assessment

- **StatsBomb Open Data:** historical shot-level xG, events and lineups in selected competition seasons. No live API. User Agreement is research-oriented; commercial use and redistribution are not cleared, and model training is not explicitly granted.
- **XGMind public archive:** match-level xG/xGA; 30-day lagged public archive; repository declares CC BY 4.0. Shot xG, penalty flags and npxG are not established by the published match archive schema. Historical research only; a release published after a historical kickoff does not prove point-in-time availability at that kickoff.
- **XGMind live API:** advertised pre-match/live API but no real payload, endpoint contract, five-league coverage, quota or terms verified. UNKNOWN until credential and terms are supplied.
- **11footy:** five-league tracked shot layer with shots.xg and shots.is_penalty; CC BY-NC 4.0, so non-commercial historical research only.
- **OpenPlay:** five leagues, 2014/15–2025/26; documented shot xG and match xG sums; data CC BY 4.0 with attribution. Static release, no current 2026/27 feed.
- **StrikerAPI:** distinct team aggregate and shot-level endpoints; xg_point_in_time is retained as a source-specific shot field. 500 free credits/month, so full five-league all-match event collection is not feasible at free scale. Terms allow own-model training and commercial derived values while account remains open; raw dataset/feed redistribution prohibited.
- **PitchAPI:** shot-level xG candidate. Terms generally permit API-output use/redistribution, but the official comparison page says it is not a licensed feed for broadcast or betting integration. Keep to private internal research/model probing until written clarification; underlying competition rights are separate.
- **API-Football:** match statistics may include xG where covered, but no universal xG/shot-level guarantee; 100 requests/day free tier.

## Five-league scope

| Provider | Premier League | La Liga | Bundesliga | Serie A | Ligue 1 | Current 2026/27 live |
|---|---|---|---|---|---|---|
| StatsBomb | Selected seasons | Selected seasons | Selected seasons | Selected seasons | Selected seasons | No |
| XGMind public archive | Verify each release | Verify each release | Verify each release | Verify each release | Verify each release | 30-day lag |
| XGMind live API | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN |
| 11footy | Tracked shots | Tracked shots | Tracked shots | Tracked shots | Tracked shots | Release-dependent |
| OpenPlay | 99.91% events | 99.98% | 99.95% | 99.74% | 99.83% | No |
| StrikerAPI | Probe required | Probe required | Probe required | Probe required | Probe required | Probe required |
| PitchAPI | Probe required | Probe required | Probe required | Probe required | Probe required | Probe required |
| API-Football | Per-fixture check | Per-fixture check | Per-fixture check | Per-fixture check | Per-fixture check | Season/fixture check |

## Strict xG acceptance
1. Keep each provider's xG/xGA in independent fields and source namespaces; never average providers.
2. Preserve source match/team IDs, competition, season, event time, collection time, release/commit and SHA-256.
3. A historical match may enter a target fixture's rolling xG history only if its kickoff and capture/publication are strictly before the target kickoff.
4. Target-match post-match xG is never a pre-match feature.
5. Penalty/npxG values require complete shots and verified penalty flags.
6. Missing xG remains NULL/UNKNOWN; team xGA means opponent shot xG, not goals conceded.
7. No current provider is certified for complete timestamped 2026/27 five-league pre-match xG coverage.


## Addendum — current provider evidence (2026-12-13)

- **XGMind public archive:** current repository README reports 25,494 completed fixtures with non-null xg_home/xg_away; last automated sync 2026-12-09 20:30 UTC; open distribution has a 30-day lag. Match-level xG/xGA and technical match stats are documented. Shot-level xG and penalty/npxG are not established by the public match table. Repository and Harvard Dataverse catalogue list CC BY 4.0. Historical challenger only; record-level pre-kickoff availability is not proven.
- **OpenPlay:** official repository reports 26,536 matches with event data and 669,404 shots with xG in v0.1.0 preview. Five-league event coverage: PL 4,556/4,560 (99.91%), La Liga 4,559/4,560 (99.98%), Serie A 4,549/4,561 (99.74%), Bundesliga 3,670/3,672 (99.95%), Ligue 1 4,229/4,236 (99.83%). Static 2014/15–2025/26 snapshot, no 2026/27 feed. Data CC BY 4.0; attribution "openplay (Noah Bair)". Review upstream data provenance before commercial use.
- **PitchAPI:** official docs advertise 77 competitions, shot-level xG/xGOT, lineups and events; Free tier 15,000 requests/day, 600/minute (live snapshot 60/minute), current and previous seasons (2025/26 and 2026/27). Pro opens archive to 2021; Data adds bulk exports. Terms last updated 29 Nov 2026 generally permit API-output use and redistribution, but the official comparison page says it is not a licensed feed for broadcast or betting integration. No third-party competition rights or exclusivity are granted; keep to private internal research/model probing until written clarification.
- **11footy:** official repo confirms five top European leagues, shots with xG, lineups and stats; rebuilt after each round; CC BY-NC 4.0. Non-commercial historical validation only.
- **StatsBomb Open Data:** selected competition-season static event data with shot-level xG, not a complete live five-league feed. Review the exact Public Data User Agreement before commercial/model deployment; public download is not blanket commercial permission.
- **XGMind live API:** live five-league coverage, exact endpoints, timestamp semantics, credit costs, quotas and storage/model/redistribution terms remain UNKNOWN until credentials, current provider terms and representative payloads are inspected.

Sources: https://github.com/ddzyx/xgmind-football-xg-dataset ; https://doi.org/10.7910/DVN/IJ84J8 ; https://github.com/nlbair/openplay ; https://github.com/nlbair/openplay/releases ; https://pitchapi.dev/terms ; https://pitchapi.dev/docs ; https://pitchapi.dev/pricing ; https://pitchapi.dev/compare ; https://github.com/fm-devlab/11footy-dataset

### Phase 2 provider-specific shot mapping

The PitchAPI shot adapter maps provider shot IDs, team/player IDs, expected_goals, optional expected_goals_on_target and the documented Penalty situation into source-isolated xG fields. Missing xGOT remains NULL. Per-shot xG is not promoted to a team match aggregate unless a complete shot set and team mapping are independently verified. Historical shot event time and collector capture time must both precede the target fixture kickoff.
