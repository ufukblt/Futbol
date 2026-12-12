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
- **PitchAPI:** shot-level xG candidate; excluded from betting production until written rights clearance.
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
