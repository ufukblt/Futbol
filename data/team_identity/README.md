# Canonical team identity registry (V65)

This directory stores five stable competition identifiers and separate global team, source-alias, and season-membership ledgers.

- league_registry.csv: five stable competition IDs, independent of team IDs.
- team_registry.csv: 121 global canonical team IDs spanning verified 2024/25, 2025/26 and 2026/27 participants.
- team_aliases.csv: 342 exact aliases: 96 official 2026/27, 96 official 2024/25, 96 pinned OpenFootball 2025/26 and 54 OpenLigaDB Bundesliga aliases (18 each for 2024/25, 2025/26 and 2026/27). Provider numeric team IDs are retained in the optional source_team_id field.
- team_membership.csv: 288 verified season memberships: 96 each for 2024/25, 2025/26 and 2026/27. Membership validity is season-bounded.

## 2024/25 official membership evidence
Observed 2026-12-27 03:41:15 Europe/Istanbul (UTC+3); UTC 2026-12-27T00:41:15Z.
- Premier League: https://www.premierleague.com/en/tables/premier-league/2024-25?round=L_1
- LaLiga: https://www.laliga.com/en-US/laliga-easports/results/2024-25/gameweek-38
- Bundesliga: https://www.bundesliga.com/en/bundesliga/matchday/2024-2025/33/fc-bayern-muenchen-vs-borussia-moenchengladbach/table
- Serie A: https://img.legaseriea.it/vimages/68347c5e/247%20-%20classifica%20Serie%20A%20Enilive%202024-2025.pdf
- Ligue 1: https://ligue1.com/fr/articles/l1_article_96-les-dates-de-reprise-des-clubs-1-l1-2425

## 2025/26 official membership evidence
Observed 2026-12-27 03:31:33 Europe/Istanbul (UTC+3); UTC 2026-12-27T00:31:33Z.
- Premier League: https://www.premierleague.com/en/tables/premier-league/2025-26
- LaLiga: https://www.laliga.com/en-GB/laliga-easports/results/2025-26/gameweek-38
- Bundesliga: https://www.bundesliga.com/en/bundesliga/matchday/2025-2026/33/vfb-stuttgart-vs-bayer-04-leverkusen/table
- Serie A: https://en.legaseriea.it/serie-a/news/recap-38-giornata-serie-a-gol-collection
- Ligue 1: https://ligue1.com/en/competitions/ligue1mcdonalds/standings?season=2025

Each season has 20 Premier League, 20 LaLiga, 18 Bundesliga, 20 Serie A and 18 Ligue 1 clubs. The 2025/26 cohort is cross-checked against the pinned CC0 OpenFootball results data (380, 380, 306, 380 and 306 completed matches respectively). OpenFootball match data remains a separate Form-only source.

## Historical-only team IDs
2024/25-only: Leicester City, Southampton; CD Leganés, Real Valladolid CF, UD Las Palmas; Holstein Kiel, VfL Bochum 1848; Empoli FC; AS Saint-Étienne, Montpellier HSC, Stade de Reims.
2025/26-only: Burnley, West Ham United, Wolverhampton Wanderers; Girona FC, RCD Mallorca, Real Oviedo; 1. FC Heidenheim 1846, FC St. Pauli, VfL Wolfsburg; US Cremonese, Hellas Verona FC, Pisa SC; FC Metz, FC Nantes.
Ipswich Town, AC Monza and Venezia FC already have global team IDs from the 2026/27 roster.

## Known alias-extract gap
The OpenFootballBase 2024/25 roster comparison file contains 95 data rows, not 96: Premier League 19, LaLiga 20, Bundesliga 18, Serie A 20, Ligue 1 18. Bournemouth is missing from the Premier League alias subset. Official PL evidence confirms its 2024/25 membership; the membership row is verified, but no OpenFootballBase alias is fabricated.

Official 2024/25 aliases are source-scoped by league under official:*_2024_25 IDs. The pinned OpenFootball 2025/26 aliases use source_id openfootball_scores. OpenLigaDB Bundesliga aliases use source_id openligadb_bundesliga_results; provider IDs were observed directly from getavailableteams for all three seasons. OpenLigaDB rows are subject to ODbL 1.0 attribution and share-alike. ESPN, PitchAPI, XGMind, 11footy and BSD aliases remain independent source-specific tasks. Fuzzy matching is prohibited.

## Resolution rules
- Missing, conflicting or ambiguous aliases resolve to UNVERIFIED.
- Alias and membership validity dates are enforced.
- Evidence timestamps must be timezone-aware ISO-8601 values.
- Duplicate team IDs, alias records, and team/league/season memberships fail closed.
- A fixture with the same canonical home and away team is rejected.
- No provider payloads, player data, private workbooks or API keys are stored here.

Run: python -m unittest -v test_team_identity_registry.py
