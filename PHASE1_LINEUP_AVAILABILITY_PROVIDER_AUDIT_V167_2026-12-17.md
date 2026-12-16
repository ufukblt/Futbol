# V167 — Phase 1 lineup, squad availability and injury-source audit

Audit date: 2026-12-17  
Status: Phase 1 OPEN / HOLD. No Phase 2 transition.

## Decision

For the free-source workflow, **StrikerAPI is the strongest rights-transparent candidate for confirmed starting XIs, historical lineup records, current squad membership and a limited squad-absence signal**. It is not a probable-XI provider and does not supply soccer injury reports. We must preserve those distinctions.

The recommended design is:
1. Use StrikerAPI's historical confirmed lineups and current squad to build a separate, explicitly labelled *model-estimated probable XI*.
2. Use the provider's absence field only as an *absence-from-recent-squads signal*.
3. Keep injury type, injury reason and return date as UNKNOWN unless an independently verified source reports them.
4. Use StrikerAPI's confirmed XI response when clubs announce the team sheet, usually about one hour before kickoff.
5. Validate the model-estimated XI against future confirmed lineups chronologically before it becomes a production feature.

No new API calls were made in this documentation audit and no credits were spent.

## StrikerAPI: official endpoint evidence

Official documentation:
- Confirmed lineups: https://strikerapi.com/docs/get-lineups
- Absence/availability: https://strikerapi.com/docs/get-injuries
- Availability detail: https://strikerapi.com/docs/get-availability
- Current squad: https://strikerapi.com/docs/get-squad
- Data timing and rights: https://strikerapi.com/docs/timing-and-rights
- Usage rights: https://strikerapi.com/docs/usage-rights

### Confirmed lineups

- `get_lineups` costs 5 credits per match.
- It returns formations, starting XIs, benches/substitutions and player IDs.
- Before kickoff it reads the announced team sheet live, usually about one hour before the match. The returned lineup is therefore a confirmed team sheet, not a prediction.
- Historical lineups are documented from 2001/02 onward, with the free plan limited to the latest two seasons.
- Free plan allowance is 500 credits/month. One hundred lineup calls would consume the entire monthly allowance before any xG or other endpoint use.
- Coverage is listed for all five target leagues, but our own row-level match coverage and missing-lineup rates still need to be measured.

### Absence signal — not an injury report

- `get_injuries` costs 5 credits per team or 10 credits for a league-wide response.
- `get_availability` also costs 5 credits per team or 10 league-wide.
- The provider explicitly says soccer has **no injury reports in this dataset**: it supplies no injury type or return date.
- `absent` means the player has been missing from at least the last two matchday squads. The provider's note says this can mean injured, suspended, ill or dropped; the endpoint cannot distinguish these reasons.
- `likely_suspended` is based on a red card in the latest match. Yellow-card suspension thresholds are not modelled and differ by league.
- Cup and European fixtures are not counted in the absence calculation.
- Therefore, never convert `absent` to `injured`, never invent a return date, and never treat a missing player as definitely unavailable for the next fixture.

### Squad endpoint

- `get_squad` costs 2 credits per team or 10 league-wide and returns registered players with positions.
- Use it as the current roster universe; it does not prove that a player is fit or available for the next match.
- Retain provider player IDs and a separate canonical player crosswalk. Do not merge by name alone.

### Rights and operational constraints

- StrikerAPI's official terms explicitly allow storing retrieved data while the account is open, research, backtesting and training the user's own models on free and paid plans.
- Derived commercial forecasts/probabilities are permitted subject to local gambling laws; keep the account open while a product uses the service.
- Raw provider data may not be redistributed as a dataset, feed, file or API. No league/club rights are granted.
- Provider data is refreshed daily, and the provider does not retain record-level revision history. Store each response privately with request parameters, provider match/team/player IDs, retrieval timestamp and SHA-256.
- The free 500-credit budget must be shared with the xG/PIT work. Do not schedule an all-league daily absence sweep by default: a five-league league-wide sweep costs 50 credits each time, or 1,500 credits over 30 days. Prioritize upcoming fixtures and check the remaining-credit header before calls.

## Other candidate providers

| Provider | Useful capability | Rights/access finding | Decision |
|---|---|---|---|
| LeagueSpy | Actual probable XI with start probabilities, expected minutes, absences, doubts and returns. Official page claims about 9/11 starters correct several days before kickoff and 95% of listed as out really miss the match in the final hour. | Five major leagues appear in its coverage claims. Essential plan refreshes every 12 hours and costs are quote-only; no public free API plan or sufficiently explicit API model-training licence was found in the reviewed pages. Its accuracy figures are provider claims, not independently reproduced here. | Best functional probable-XI lead, but not usable in the free-only workflow until price and written storage/training/betting rights are confirmed. |
| API-Football | Confirmed lineups and injury/suspension endpoint. Lineups normally appear 20–40 minutes before kickoff where covered; injuries update about every four hours. | Free tier advertises 100 requests/day. Official terms say data comes from partners, prohibit resale and warn that betting-platform use may require additional rights; no explicit model-training grant was located. Coverage is competition-dependent. | Keep as a conditional backup/reference. Do not train or use in a commercial betting product without written permission and per-league coverage verification. |
| ESPN public endpoints | Scoreboard, event summaries, and probes for lineup/injury fields. | Current previous audit found no confirmed XI and injury feeds empty/unverified across the five leagues; automated data rights are not established. | Keep as independent fixture/result cross-check only; empty feeds stay UNKNOWN. |
| StrikerAPI | Confirmed XI, current squads and squad-absence signal. | Rights explicitly permit own-model training and derived commercial outputs, subject to terms; free 500 credits/month. | Selected for confirmed XI and absence signal, not for provider probable XI or injury diagnosis. |

Official references:
- LeagueSpy API and plans: https://leaguespy.com/api
- LeagueSpy competition coverage: https://leaguespy.com/api/coverage
- LeagueSpy Turkish API description: https://leaguespy.com/tr/api
- API-Football terms: https://www.api-football.com/terms
- API-Football lineup documentation: https://www.api-football.com/documentation-v3
- API-Football pricing: https://www.api-football.com/pricing
- StrikerAPI usage rights: https://strikerapi.com/docs/usage-rights

## Proposed probable-XI model — separate from provider facts

A transparent model-estimated XI can be built from the latest confirmed league-only starting lineups, player minutes, position, squad membership and the limited absence signal. It must not be represented as a provider prediction or as a confirmed lineup.

Proposed safeguards:
- Only use lineups from completed matches retrieved and timestamped before the target kickoff.
- Keep league-only and cup/European appearances separate.
- Score players by recent starts, minutes, position fit and continuity; do not treat a missing squad entry as an injury.
- If absence signal is present, label the reason UNKNOWN and lower confidence rather than automatically deleting the player.
- Keep model-estimated XI, provider-confirmed XI and any third-party probable XI in separate fields.
- Produce a probability/confidence per player and an explicit UNKNOWN state where evidence is insufficient.
- Evaluate exact XI overlap, per-position accuracy, player start-probability calibration and coverage by league, using chronological match-date clusters. Do not tune weights on the same matches used for evaluation.

This model is not implemented or approved by this report. Its historical training/backtest dataset and 3-window validation remain open tasks.

## Immediate implementation sequence

1. Add a credit-aware private StrikerAPI collector for `get_lineups`, `get_squad` and `get_injuries`/ `get_availability`.
2. Query only upcoming target fixtures and teams; read the remaining-credit header before each batch.
3. Save immutable, private response snapshots and hashes. Publish only sanitized counts.
4. Build canonical team/player crosswalk checks; quarantine ambiguous name matches.
5. Generate a first model-estimated XI candidate from prior league-only starting XIs, preserving UNKNOWN availability.
6. Backtest against actual confirmed lineups across chronological windows. If minimum sample and coverage cannot be met on the free allowance, keep the model in HOLD rather than inventing or lowering thresholds.

## Phase 1 status after this audit

- StrikerAPI provider rights: cleared for own-model training and derived commercial outputs under its published terms.
- Confirmed lineups: documented endpoint and rights; five-league live coverage not yet measured.
- Injury reports: not provided by StrikerAPI; injury reason/return date remains UNKNOWN.
- Absence proxy: documented, but not an injury classification.
- Probable XI: LeagueSpy is a promising paid candidate; free rights-cleared provider not established. Model-generated probable XI is a possible separate route, not yet validated.
- Phase 1 remains OPEN / HOLD. No model coefficients, workbook data, forecast locks or audit records were changed.
