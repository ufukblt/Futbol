# Phase 1 — Official 2024/25 team alias backfill (V65)

Date: 2026-12-27 03:41 Istanbul (UTC+3)  
Source aliases: official league pages only  
Status: 96/96 official aliases verified; third-party OpenFootballBase alias extract remains separate.

## Coverage

| League | Official aliases | Source |
|---|---:|---|
| Premier League | 20 | https://www.premierleague.com/en/tables/premier-league/2024-25?round=L_1 |
| LaLiga | 20 | https://www.laliga.com/en-US/laliga-easports/results/2024-25/gameweek-38 |
| Bundesliga | 18 | https://www.bundesliga.com/en/bundesliga/matchday/2024-2025/33/fc-bayern-muenchen-vs-borussia-moenchengladbach/table |
| Serie A | 20 | https://img.legaseriea.it/vimages/68347c5e/247%20-%20classifica%20Serie%20A%20Enilive%202024-2025.pdf |
| Ligue 1 | 18 | https://ligue1.com/fr/articles/l1_article_96-les-dates-de-reprise-des-clubs-1-l1-2425 |

Each alias is an exact name as presented by the corresponding official league source, scoped by a distinct source ID and 2024/25 validity window (2024-07-01 through 2025-06-30). Abbreviations such as Serie A's official uppercase short names and Ligue 1's official abbreviations (LOSC, OM, OL, ASSE, PSG) are retained exactly as displayed, not fuzzy-normalized into another provider's aliases.

## Registry

- Added 96 official 2024/25 alias rows.
- Global team IDs: 121.
- Alias rows: 288 (96 official 2024/25 + 96 OpenFootball 2025/26 + 96 official 2026/27).
- Membership rows: 288 (96 per season).
- Added tests for exact 2024/25 source resolution and season-expiry rejection.
- OpenFootballBase 2024/25 comparison data is not mixed into the official alias set. Its 95-row alias extract is separately quarantined because the PL Bournemouth alias is missing and the release uses Wikipedia-derived CC BY-SA 4.0 material.

## Remaining provider aliases

ESPN, OpenLigaDB, PitchAPI, XGMind, 11footy and BSD remain separate. They will be added only from provider-observed names/IDs and with their own rights status. No provider alias is inferred from official or another provider's label.

No match data, xG, 529-match archive, model coefficients or forecast locks changed. Phase 1 remains HOLD; Phase 2 remains closed.
