# PHASE 1 — 2023/24 five-league roster comparison (V106)
Date: 2026-12-14

## Input and scope
Compared the 2023/24 rows from the pinned OpenFootballBase extraction (workflow run 49279715373) with season-specific reference sources.
- Total rows: 96
- Premier League: 20
- LaLiga: 20
- Bundesliga: 18
- Serie A: 20
- Ligue 1: 18
- All expected league-season counts are present.
- Original OpenFootballBase club labels retained. Explicit name mappings are recorded in the generated comparison extract; they are not silent rewrites.

## Comparison summary
All 96 source labels were mapped to a club name in the relevant season-specific reference set. No unmatched membership row remained after explicit name normalization.
This is a set comparison. It does not prove that the upstream dataset's source rights permit model training or that the names are official provider IDs.

Evidence levels:
1. Premier League — 20/20 corroborated by the Premier League 2025/26 Handbook's historical 2023/24 final table and the Premier League's 2023/24 member-club announcement. Official evidence.
2. LaLiga — 20/20 corroborated by LaLiga's official September 2023 2023/24 LCPD register, which lists all 20 LaLiga EA Sports clubs. Official evidence.
3. Bundesliga — 18/18 corroborated by the official Bundesliga 2023/24 club statistics listing, which enumerates the 18 participating clubs. Official evidence.
4. Serie A — 20/20 corroborated by Lega Serie A official Communicato Ufficiale no. 258, dated 3 June 2024, listing all 20 clubs in the 2023/24 final classification. Official evidence.
5. Ligue 1 — 18/18 club count confirmed by LFP's 2023/24 Licence Club report, which explicitly refers to 18 first-division clubs; exact club set cross-checked against RSSSF's 2023/24 final table. The LFP page names only selected clubs in its summary, so the full 18-name set is not promoted to official roster certification. Status: official count + independent secondary list.

## Important name mappings
- Premier League source labels generally carry the suffix “F.C.”; the reference member register uses shortened club names.
- LaLiga: Athletic Bilbao → Athletic Club; Atlético Madrid → Atlético de Madrid; Celta de Vigo → RC Celta; Real Madrid CF → Real Madrid; CA Osasuna → C.A. Osasuna.
- Bundesliga: FC Bayern Munich → FC Bayern München; FSV Mainz 05 → 1. FSV Mainz 05; TSG 1899 Hoffenheim → TSG Hoffenheim; VfL Bochum → VfL Bochum 1848; 1. FC Heidenheim → 1. FC Heidenheim 1846.
- Serie A: source club names mapped to official short-form final-table labels (e.g. Inter Milan → INTER, A.C. Monza → MONZA).
- Ligue 1: Clermont Foot → Clermont Foot Auvergne 63; Montpellier HSC → Montpellier-Hérault SC; Racing Club de Strasbourg Alsace → RC Strasbourg Alsace; Stade Brestois 29 → Stade Brestois; Paris Saint-Germain F.C. → Paris-Saint-Germain FC; Stade Rennais F.C. → Stade Rennais FC.

## Sources
- Premier League Handbook, historical 2023/24 table: https://resources.premierleague.pulselive.com/premierleague/document/2025/07/24/99839920-d274-42aa-a2ac-e5612b4f6c61/PL_Handbook_25-26_Digital_24.07.pdf#page=401
- Premier League 2023/24 member announcement: https://www.premierleague.com/en/news/3537056
- LaLiga official 2023/24 LCPD register: https://assets.laliga.com/assets/2023/09/14/originals/595b26261f51b87af9eb417eaa740a32.pdf
- Bundesliga official 2023/24 club statistics: https://www.bundesliga.com/en/bundesliga/stats/clubs/goals/2023-2024
- Lega Serie A official final classification: https://img.legaseriea.it/vimages/665da015/258%20-%20classifica%20Serie%20A%20TIM%202023-2024.pdf
- LFP 2023/24 Licence Club report (official count, selected names only): https://www.lfp.fr/article/le-bilan-2023-2024-de-la-licence-club
- RSSSF France 2023/24 final table (secondary full list): https://www.rsssf.org/tablesf/fran2024.html

## Decision
2023/24 comparison completed: all 96 rows mapped; 4 leagues have full season-specific official corroboration; Ligue 1 has official count plus secondary full-list corroboration only.
No membership rows promoted into prediction inputs. No match, xG, lineup, model coefficient, forecast lock, or canonical workbook data changed.
Next: 2024/25 roster cross-check using the same source hierarchy, while maintaining explicit UNVERIFIED status wherever the full official list is unavailable.
Phase 1 remains HOLD.
