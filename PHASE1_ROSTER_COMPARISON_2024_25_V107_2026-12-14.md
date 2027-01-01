# PHASE 1 — 2024/25 five-league roster comparison (V107)
Date: 2026-12-14

## Input
- Pinned OpenFootballBase release data-1.46.5 extract from successful workflow run 49279715373.
- 2024/25 rows: 96 (PL 20, LaLiga 20, Bundesliga 18, Serie A 20, Ligue 1 18).
- Exact source names retained; normalized names are in data/phase1/roster_alias_reconciliation_2024_25.csv.
- Comparison found no missing or extra club after explicit alias normalization.

## Season-specific official evidence
- Premier League 20/20: official 2024/25 Premier League Annual Report shows all 20 club crests and identifies the season's clubs.
- LaLiga 20/20: official LaLiga 2024/25 season document lists the 16 participating clubs in its away-fan reciprocity agreement; official Matchday 38 page lists the final ten fixtures and all 20 participants. Together, these establish the full 20-club season cohort.
- Bundesliga 18/18: official DFL Economic Report 24/25 includes the final Bundesliga 2024-25 standings with all 18 clubs.
- Serie A 20/20: Lega Serie A Communicato Ufficiale no. 247 dated 26 May 2025 lists all 20 clubs in the 2024/25 final classification.
- Ligue 1 18/18: official LFP 2024/25 season calendar explicitly states 18 clubs and its nine opening fixtures cover all 18 clubs. Official LFP club-restart schedule independently lists the 18 participants.

## Name reconciliation
CSV records 96 explicit rows and maps source labels to the official source spelling. Main differences:
- Premier League: OpenFootballBase adds “F.C.” suffixes to most clubs.
- LaLiga: Athletic Bilbao → Athletic Club; Atlético Madrid → Atlético de Madrid; Celta de Vigo → Celta; RCD Espanyol → RCD Espanyol de Barcelona; Real Madrid CF → Real Madrid; Real Valladolid → Real Valladolid CF.
- Bundesliga: FC Bayern Munich → FC Bayern München; FSV Mainz 05 → 1. FSV Mainz 05; SC Freiburg → Sport-Club Freiburg; TSG 1899 Hoffenheim → TSG Hoffenheim; VfL Bochum → VfL Bochum 1848; 1. FC Heidenheim → 1. FC Heidenheim 1846.
- Serie A: official final classification uses short uppercase names (e.g. Inter Milan → INTER, A.C. Monza → MONZA).
- Ligue 1: AS Monaco FC → AS Monaco; AS Saint-Étienne → AS Saint-Etienne; Le Havre AC → Havre AC; Lille OSC → LOSC Lille; Paris Saint-Germain F.C. → Paris Saint-Germain; Racing Club de Strasbourg Alsace → RC Strasbourg Alsace.

## Evidence references
- Premier League Annual Report 2024/25: https://resources.premierleague.pulselive.com/premierleague/document/2025/11/17/40ca290f-0ea5-42ff-a9a8-a130ba584940/2024-25-Premier-League-Annual-Report.pdf#page=55
- LaLiga 2024/25 competition document: https://assets.laliga.com/assets/2025/09/22/originals/6b36e0b7d3f8a14b19f268105946a787.pdf#page=9
- LaLiga official Matchday 38 results: https://www.laliga.com/en-US/laliga-easports/results/2024-25/gameweek-38
- DFL Economic Report 24/25, final standings: https://report.bundesliga.de/2425/en/_assets/downloads/rep-german-licensed-football-er25.pdf#page=10
- Lega Serie A Communicato Ufficiale no. 247: https://img.legaseriea.it/vimages/68347c5e/247%20-%20classifica%20Serie%20A%20Enilive%202024-2025.pdf
- LFP official 2024/25 calendar: https://ligue1.com/fr/articles/l1_article_54-
- LFP official 18-club restart schedule: https://ligue1.com/fr/articles/l1_article_96-les-dates-de-reprise-des-clubs-1-l1-2425

## Limits
- This validates season membership, not match/player data, team IDs, provider rights, or matchday lineups.
- It does not resolve OpenFootballBase upstream rights for model training or redistribution.
- No model inputs, xG, coefficients, canonical workbook, or forecast locks were modified.

## Decision
2024/25: 96/96 club labels reconciled against season-specific official evidence; all five leagues have official corroboration.
Next: 2025/26 season comparison, then 2026/27, then return to remaining Phase 1 blockers.
Phase 1 remains HOLD.

## V65 correction — 2026-12-27: roster comparison file row-count gap

A direct count of `data/phase1/roster_alias_reconciliation_2024_25.csv` finds 95 data rows, not 96: Premier League 19, LaLiga 20, Bundesliga 18, Serie A 20 and Ligue 1 18. The Premier League subset omits Bournemouth. The official Premier League final table lists all 20 clubs including Bournemouth: https://www.premierleague.com/en/tables/premier-league/2024-25?round=L_1.

This is an alias-extract completeness gap, not a membership gap. The V65 identity ledger contains Bournemouth's verified 2024/25 membership, but no OpenFootballBase alias is fabricated; it remains unresolved. The original 2024/25 comparison file is retained unchanged for auditability.
