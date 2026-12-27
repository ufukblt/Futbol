# Canonical team identity registry (V65)

This directory stores five stable competition identifiers and separate global team, source-alias, and season-membership ledgers.

- `league_registry.csv`: five stable competition IDs, independent of team IDs.
- `team_registry.csv`: 110 global canonical team IDs spanning the verified 2025/26 and 2026/27 participants (96 current-season clubs plus 14 historical-only clubs).
- `team_aliases.csv`: 192 exact aliases: 96 official 2026/27 aliases and 96 OpenFootball 2025/26 aliases, each scoped by source, league and validity dates. Other provider aliases remain pending.
- `team_membership.csv`: 192 verified season memberships: 96 for 2025/26 and 96 for 2026/27. Membership validity is season-bounded; a club can retain one global team ID across seasons and promotion/relegation.

## Evidence and coverage

2026/27 names and memberships were captured from official league pages on 2026-12-27 02:14:50 Europe/Istanbul (UTC+3); the corresponding UTC timestamp is 2026-12-26T23:14:50Z.

2025/26 memberships were backfilled from official final standings/final-matchday pages, observed 2026-12-27 03:31:33 Europe/Istanbul (UTC+3); the corresponding UTC timestamp is 2026-12-27T00:31:33Z. The five evidence pages are:
- Premier League: https://www.premierleague.com/en/tables/premier-league/2025-26
- LaLiga: https://www.laliga.com/en-GB/laliga-easports/results/2025-26/gameweek-38
- Bundesliga: https://www.bundesliga.com/en/bundesliga/matchday/2025-2026/33/vfb-stuttgart-vs-bayer-04-leverkusen/table
- Serie A: https://en.legaseriea.it/serie-a/news/recap-38-giornata-serie-a-gol-collection
- Ligue 1: https://ligue1.com/en/competitions/ligue1mcdonalds/standings?season=2025

The 2025/26 season has 20 Premier League, 20 LaLiga, 18 Bundesliga, 20 Serie A and 18 Ligue 1 clubs. The official evidence is cross-checked against the pinned CC0 OpenFootball 2025/26 results cohort (380, 380, 306, 380 and 306 completed matches respectively). The OpenFootball match file remains a separate Form-only source and is not imported into this identity ledger.

Historical-only team IDs added for 2025/26: Burnley, West Ham United, Wolverhampton Wanderers; Girona FC, RCD Mallorca, Real Oviedo; 1. FC Heidenheim 1846, FC St. Pauli, VfL Wolfsburg; US Cremonese, Hellas Verona FC, Pisa SC; FC Metz and FC Nantes.

Source-specific aliases from OpenFootball, ESPN, OpenLigaDB, PitchAPI, XGMind and 11footy are not inferred from display-name similarity. Their independent aliases are the next ordered task and must be added only after inspecting each provider's own identifiers and names. The current 2026/27 official aliases remain the only aliases in this ledger at this stage.

## Resolution rules

- Missing, conflicting or ambiguous aliases resolve to `UNVERIFIED`.
- Fuzzy matching is prohibited.
- Alias and membership validity dates are enforced when resolving a fixture with its match date.
- Evidence timestamps must be timezone-aware ISO-8601 values.
- Duplicate team IDs, duplicate alias records, and duplicate team/league/season memberships fail closed.
- A fixture with the same canonical home and away team is rejected.
- No provider payloads, player data, private workbooks or API keys are stored here.

Run the isolated tests with `python -m unittest -v test_team_identity_registry.py`.
