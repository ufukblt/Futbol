# Phase 1 — 2025/26 historical team membership backfill (V65)

Date: 2026-12-27 03:31 Istanbul (UTC+3)  
Branch: `v65/autonomous-gap-closure-20261227`  
Status: `PREVIOUS_SEASON_MEMBERSHIPS_BACKFILLED; PROVIDER_ALIAS_MAPPING_OPEN`

## Scope and evidence

Backfilled the prior 2025/26 season into the existing global team identity registry without changing the current 2026/27 membership rows. Each league's membership rows cite an official league final standings or final-matchday page and carry a timezone-aware observation timestamp (2026-12-27T00:31:33Z).

| League | 2025/26 clubs | Evidence |
|---|---:|---|
| Premier League | 20 | https://www.premierleague.com/en/tables/premier-league/2025-26 |
| La Liga | 20 | https://www.laliga.com/en-GB/laliga-easports/results/2025-26/gameweek-38 |
| Bundesliga | 18 | https://www.bundesliga.com/en/bundesliga/matchday/2025-2026/33/vfb-stuttgart-vs-bayer-04-leverkusen/table |
| Serie A | 20 | https://en.legaseriea.it/serie-a/news/recap-38-giornata-serie-a-gol-collection |
| Ligue 1 | 18 | https://ligue1.com/en/competitions/ligue1mcdonalds/standings?season=2025 |
| **Total** | **96** | Official league evidence |

The official membership counts are cross-checked against the pinned CC0 OpenFootball 2025/26 completed-results cohort: 380 Premier League, 380 La Liga, 306 Bundesliga, 380 Serie A and 306 Ligue 1 matches (1,752 total). OpenFootball remains results-only and independent; no match rows or xG fields are copied into the identity ledger.

## Registry changes

- Global team identities: 96 -> 110 (+14 clubs not present in the 2026/27 participant list).
- Season memberships: 96 -> 192 (+96 prior-season memberships).
- 2025/26 memberships: 20 PL, 20 La Liga, 18 Bundesliga, 20 Serie A, 18 Ligue 1.
- 2026/27 memberships remain unchanged at 96.
- Current official aliases remain unchanged at 96. Historical OpenFootball/provider aliases are deliberately deferred to the next ordered task; no fuzzy mapping is used.
- 2025/26 validity dates are 2025-07-01 through 2026-06-30. 2026/27 rows retain their original 2026-07-01 onward validity.
- Added a fail-closed duplicate team/league/season membership check and regression coverage for both seasons.

## Historical-only identities added

- England: Burnley, West Ham United, Wolverhampton Wanderers.
- Spain: Girona FC, RCD Mallorca, Real Oviedo.
- Germany: 1. FC Heidenheim 1846, FC St. Pauli, VfL Wolfsburg.
- Italy: US Cremonese, Hellas Verona FC, Pisa SC.
- France: FC Metz, FC Nantes.

## Integrity and limitations

- Team IDs are global and do not contain league IDs.
- Promotion/relegation changes only the season membership relation, not the team's global identity.
- This is a two-season membership registry, not yet a complete 12-season historical team identity map.
- Provider-specific aliases (ESPN, OpenLigaDB, PitchAPI, XGMind, 11footy, BSD and OpenFootball) are not added in this step. They require a separate source-scoped exact mapping and evidence.
- No 529-match archive, model coefficient, forecast lock, xG provider namespace or canonical workbook was modified.
- Phase 1 remains OPEN / HOLD; Phase 2 remains closed.

## Validation

The pull-request regression workflow now validates 110 global team IDs, 96 current official aliases and 192 memberships, with 96 memberships in each of 2025/26 and 2026/27. Duplicate team/league/season memberships fail closed.
