# Phase 1 — 2024/25 official team membership backfill (V65)

Date: 2026-12-27 03:41 Istanbul (UTC+3)  
Branch: v65/autonomous-gap-closure-20261227  
Status: 2024_25_OFFICIAL_MEMBERSHIP_VERIFIED; OPENFOOTBALLBASE_ALIAS_GAP_RECORDED

## Official membership evidence

| League | Clubs | Official evidence |
|---|---:|---|
| Premier League | 20 | https://www.premierleague.com/en/tables/premier-league/2024-25?round=L_1 |
| La Liga | 20 | https://www.laliga.com/en-US/laliga-easports/results/2024-25/gameweek-38 |
| Bundesliga | 18 | https://www.bundesliga.com/en/bundesliga/matchday/2024-2025/33/fc-bayern-muenchen-vs-borussia-moenchengladbach/table |
| Serie A | 20 | https://img.legaseriea.it/vimages/68347c5e/247%20-%20classifica%20Serie%20A%20Enilive%202024-2025.pdf |
| Ligue 1 | 18 | https://ligue1.com/fr/articles/l1_article_96-les-dates-de-reprise-des-clubs-1-l1-2425 |
| **Total** | **96** | |

LaLiga's official Matchday 38 page lists ten final fixtures covering all 20 clubs; Bundesliga's official final table lists all 18; the LFP article explicitly names all 18 clubs. The official Premier League table and Lega Serie A final classification provide the full 20-club cohorts.

## Registry changes

- Added 96 official 2024/25 memberships.
- Added 11 new global team IDs not present in the 2025/26 or 2026/27 participant sets. Ipswich Town, AC Monza and Venezia FC already had global team IDs.
- Team registry: 110 -> 121 global teams.
- Membership ledger: 192 -> 288 rows (96 per season for 2024/25, 2025/26 and 2026/27).
- The 2025/26 and 2026/27 membership rows are retained unchanged.
- No 2024/25 provider aliases were added in this membership-only step.

## Historical-only identities added

- England: Leicester City, Southampton.
- Spain: CD Leganés, Real Valladolid CF, UD Las Palmas.
- Germany: Holstein Kiel, VfL Bochum 1848.
- Italy: Empoli FC.
- France: AS Saint-Étienne, Montpellier HSC, Stade de Reims.

## Known alias-extract discrepancy

The existing OpenFootballBase 2024/25 roster comparison CSV contains 95 data rows rather than the 96 claimed by its report: PL 19, La Liga 20, Bundesliga 18, Serie A 20, Ligue 1 18. Bournemouth is absent from the PL alias subset. The official Premier League final table independently confirms Bournemouth's membership. The official 2024/25 membership row is therefore verified, but the missing OpenFootballBase source alias is deliberately left unresolved; no name is guessed.

## Integrity

- Validity: 2024-07-01 through 2025-06-30.
- Global team IDs remain independent of league IDs.
- Duplicate team/league/season memberships fail closed.
- No provider match rows, xG fields, 529-match archive, model coefficients or forecast locks changed.
- Phase 1 remains HOLD; Phase 2 remains closed.
