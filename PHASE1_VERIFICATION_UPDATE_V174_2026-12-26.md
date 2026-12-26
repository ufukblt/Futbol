# Phase 1 Verification Update V174 — 2026-12-26

## Executive decision

**Phase 1 remains HOLD. Phase 2 is not authorized.**

The confirmed-lineup and injury-source audit found partial confirmed-XI coverage but no structured injury/availability source in the private database. No new paid or rights-restricted provider was activated.

## 1. Current PitchAPI lineup evidence

Direct Supabase audit of `pitchapi_lineup_snapshots`:

| Measure | Result |
|---|---:|
| Immutable lineup snapshots | 403 |
| Unique fixtures | 53 |
| Predicted snapshots | 397 |
| Confirmed-both snapshots | 6 |
| Fixtures with predicted-only latest evidence | 47 |
| Confirmed-both fixtures | 6 |
| Snapshots with exactly 11 starters per side | 403/403 |
| Invalid lineup/match hashes | 0 |

Confirmed-both coverage by league:
- La Liga: 3.
- Premier League: 1.
- Serie A: 2.
- Bundesliga: 0.
- Ligue 1: 0.

The six confirmed-both records were first observed between 3.8 and 39.2 minutes before kickoff. Their home and away lineups each contain 11 starters and both payload hashes are valid.

The 397 predicted snapshots are not confirmed lineups and do not count toward confirmed-XI coverage. A predicted player being present in an XI is not proof that the player started.

The current store has no structured injury, availability or suspension table. No injury records were found in the public schema. Missing injury information must remain `UNKNOWN`, not be interpreted as a fully fit squad.

## 2. Candidate source decisions

### API-Football Free — excluded for current-season use
- Official documentation lists lineups and injuries endpoints.
- The free plan is limited to seasons Year-4 through Year-2; as of 2026 this is historical coverage, not 2026/27.
- Free quota is 100 requests/day and 10 requests/minute.
- Terms do not grant betting-platform use or raw-data resale/publication; additional rights may be required.
- Decision: do not connect for 2026/27 lineups or injury inputs.

### Highlightly — blocked by betting-use terms
- The free Basic plan advertises 100 requests/day and a confirmed-XI endpoint.
- The endpoint documentation describes confirmed lineups from 40 minutes before kickoff through 120 minutes after, refreshed every 15 minutes.
- Highlightly Terms §7.1.6 prohibit using the service or data in connection with betting or gambling operations.
- Decision: blocked for this betting-prediction project unless the provider issues an explicit written waiver. Do not treat its free quota as permission.

### StrikerAPI — not selected
- Provider terms describe model-training and derived-output permissions, but the user previously rejected the service due to cost/credit budget.
- The free allowance is 500 credits/month; confirmed lineups cost credits, and the soccer availability response is an absence proxy rather than an injury report with type and expected return date.
- Decision: do not spend credits or trigger additional calls unless the user explicitly reopens this source.

### ESPN — research-only cross-check
- Public endpoint behaviour and community documentation expose injury/lineup probes, but no official public API contract or model-training/betting reuse grant was established.
- Decision: do not use ESPN injury or lineup snapshots in production features or commercial locks. Keep only as a separately labelled research cross-check.

### FotMob / SofaScore — not selected
- No documented, rights-cleared public API suitable for automated five-league injury/confirmed-XI ingestion was established.
- Unofficial endpoints and scraping wrappers are not sufficient evidence of permission to store, train on or redistribute the data.
- Decision: no automated ingestion.

### Official league and club match centres — manual evidence only
- Official match centres and club news can provide team news, injury updates and published starting XIs.
- Coverage and publication formats differ by league and club; there is no single verified structured free API across all five leagues in this audit.
- Decision: use only as human-verified evidence with source URL, publication time, first-observed time and a payload hash. Do not bulk scrape or treat editorial probable XIs as confirmed.

## 3. Source-use rules for the model

1. `CONFIRMED_BOTH` requires 11 starters for each team, provider confirmation flags, valid payload hashes and an observed-at timestamp before kickoff.
2. `PREDICTED` lineups remain separate from confirmed lineups and may not satisfy the confirmed-XI acceptance criterion.
3. Injury/availability states must distinguish `OUT`, `DOUBTFUL`, `QUESTIONABLE`, `SUSPENDED`, `AVAILABLE_CONFIRMED` and `UNKNOWN`.
4. Absence from an injury list does not imply availability.
5. Every injury/availability record needs player ID, team ID, status, reason (when explicitly reported), expected return (when explicitly reported), source URL, published time, first-observed time and source hash.
6. No injury or lineup source may be merged into another provider's data without an explicit provider ID crosswalk and independent provenance.

## 4. Phase 1 acceptance status

Completed:
- PitchAPI confirmed-XI snapshots are hash-verified.
- Six confirmed-both lineups are verified as observed before kickoff.
- Predicted and confirmed lineups remain separate.
- Source rights restrictions have been recorded; Highlightly and API-Football are blocked for the intended current-season betting use, and StrikerAPI remains unselected.

Still open:
1. Establish confirmed XI coverage across all five leagues, not just three.
2. Establish a structured, rights-cleared injury/availability/suspension source across all five leagues.
3. Preserve `UNKNOWN` states when a team or player has no verified report.
4. Reach at least 100 new, rights-cleared prospective immutable locks across the five leagues.
5. Complete the six quarantined PitchAPI lock audit and remaining rights/point-in-time gates.

**Final status: HOLD.** Six confirmed lineups are not sufficient five-league coverage, and there is no structured injury feed. No predicted lineup is promoted to confirmed status; no injury absence is inferred from missing data.
