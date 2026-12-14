# PHASE 1 — Historical XGMind Season Integrity Audit V97
Date: 2026-12-14

## Scope
Read-only audit of `public.xgmind_public_archive_match_xg` in Supabase project `lkxrcrwvcloqdlwyvbdv`. No source rows, hashes, quarantine records, candidate views, or model coefficients were modified.

## Evidence from the live database
Grouped by `season_year, league, country`:

| season_year | competition label | country | rows | first match | last match |
|---:|---|---|---:|---|---|
| 2022 | Bundesliga | Germany | 171 | 2023-01-20 | 2023-05-27 |
| 2022 | La Liga | Spain | 211 | 2023-01-20 | 2023-06-04 |
| 2022 | Ligue 1 | France | 190 | 2023-01-27 | 2023-06-03 |
| 2022 | Premier League | England | 193 | 2023-01-18 | 2023-05-28 |
| 2022 | Serie A | Italy | 201 | 2023-01-21 | 2023-06-11 |
| 2023 | Bundesliga | Germany | 306 | 2023-08-18 | 2024-05-18 |
| 2023 | La Liga | Spain | 380 | 2023-08-11 | 2024-05-26 |
| 2023 | Ligue 1 | France | 306 | 2023-08-11 | 2024-05-19 |
| 2023 | Premier League | England | 380 | 2023-08-11 | 2024-05-19 |
| 2023 | Serie A | Brazil | 70 | 2023-04-15 | 2023-12-07 |
| 2023 | Serie A | Italy | 380 | 2023-08-19 | 2024-06-02 |
| 2024 | Bundesliga | Germany | 306 | 2024-08-23 | 2025-05-17 |
| 2024 | La Liga | Spain | 380 | 2024-08-15 | 2025-05-25 |
| 2024 | Ligue 1 | France | 306 | 2024-08-16 | 2025-05-17 |
| 2024 | Premier League | England | 380 | 2024-08-16 | 2025-05-25 |
| 2024 | Serie A | Brazil | 64 | 2024-04-14 | 2024-12-08 |
| 2024 | Serie A | Italy | 379 | 2024-08-17 | 2025-05-25 |
| 2025 | Bundesliga | Germany | 306 | 2025-08-22 | 2026-05-16 |
| 2025 | La Liga | Spain | 379 | 2025-08-15 | 2026-05-24 |
| 2025 | Ligue 1 | France | 306 | 2025-08-15 | 2026-05-17 |
| 2025 | Premier League | England | 379 | 2025-08-15 | 2026-05-24 |
| 2025 | Serie A | Brazil | 380 | 2025-03-29 | 2025-12-07 |
| 2025 | Serie A | Italy | 380 | 2025-08-23 | 2026-05-24 |

2026 rows also show out-of-scope labels: Bundesliga/Austria 51, Premier League/Ukraine 6, Serie A/Brazil 311. Those were already handled by the existing current-season quarantine/candidate controls; raw source remains unchanged.

## Key findings
1. `season_year` behaves like the starting calendar year for completed August–May seasons in 2023–2025, but 2022 rows only cover January–June 2023. Therefore it is not safe to interpret the field as a complete season key without a documented source definition.
2. The `Serie A` label is not globally unique: Brazil rows appear alongside Italy rows for 2023, 2024, and 2025. Country must be part of the competition identity; label-only joins are prohibited.
3. The sample records expose `league_code`, but each league/country/year group has a single opaque `QXC-LG-*` value. The field does not itself prove the official competition identity. `source_url` points to the generic XGMind homepage, not a match-level official source.
4. The GitHub dataset README describes anonymized `QXC-LG-*` competition codes, a CC BY 4.0 label, and compilation from publicly available sports statistics. It does not provide upstream provider/source attribution or per-match provenance sufficient to independently validate rights.
5. The repository states the xG archive is a 30-day-lagged historical archive; this does not establish pre-kickoff point-in-time capture for past matches.

## Independent public evidence reviewed
- XGMind dataset README: https://github.com/ddzyx/xgmind-football-xg-dataset
- Harvard Dataverse catalog record: https://datasetcatalog.nlm.nih.gov/dataset?q=0003511337
- Premier League 2025/26 official club listing: https://www.premierleague.com/en/news/4373817/get-to-know-all-the-2025-26-premier-league-clubs-with-video-guides
- UEFA European Football Directory 2025/26: https://editorial.uefa.com/resources/029f-1f1d6ade076e-783243385d05-1000/uefa_european_football_directory_2025-26.pdf

## Disposition
- Keep the existing XGMind candidate view restricted to already verified 2026/27 roster rows.
- Do not extend the 2026/27 roster crosswalk backward to 2022–2025.
- Do not certify historical XGMind rows based only on country/league labels, opaque competition codes, or current team names.
- Next safe step: acquire season-specific official competition club lists for each league and each historical season, then reconcile both teams and competition metadata. Keep all uncertain rows quarantined or excluded from model input.
- XGMind upstream rights and model-training permission remain UNVERIFIED. The public CC BY 4.0 label is not sufficient evidence of upstream rights clearance.
- Phase 1 remains HOLD. No Phase 2/3 transition authorized.
