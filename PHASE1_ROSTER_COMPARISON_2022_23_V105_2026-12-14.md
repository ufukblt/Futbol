# PHASE 1 — 2022/23 five-league membership comparison (V105)
Date: 2026-12-14

## Input
- OpenFootballBase extracted CSV from workflow run 49279715373.
- 2022/23 source rows: 98 (PL 20, LaLiga 20, Bundesliga 18, Serie A 20, Ligue 1 20).
- Compared against season-specific reference club lists. Original source labels preserved; alias differences recorded separately.

## Comparison result
- All five leagues have the expected number of clubs.
- Set comparison found no unmatched membership after known naming variants were normalized.
- This is a list-comparison result, not blanket official certification of every row.

League-by-league evidence tier:
- Premier League: 20/20 set match against the official Premier League 2022/23 annual report club crests and official 2022/23 membership announcement. Official evidence.
- LaLiga: 20/20 set match against LaLiga's 2022/23 season-specific LCPD document. Official document; contains LaLiga Santander section and additional divisions, so only top-division names were compared.
- Bundesliga: 18/18 set match against DFB Datencenter 2022/23 club list / Fairplay ranking. Official DFB reference.
- Serie A: 20/20 set match against a season-specific five-league financial report table. Secondary source; NOT official league certification.
- Ligue 1: 20/20 set match against the same season-specific five-league financial report table. Secondary source; NOT official league certification.

## Alias-only differences
Stored in `data/phase1/roster_alias_reconciliation_2022_23.csv`.
- LaLiga: Athletic Bilbao ↔ Athletic Club; Atlético Madrid ↔ Atlético de Madrid.
- Bundesliga: FC Bayern Munich ↔ FC Bayern München; FSV Mainz 05 ↔ 1. FSV Mainz 05.
- Serie A: A.C. Monza ↔ AC Monza; Inter Milan ↔ FC Internazionale; U.S. Salernitana 1919 ↔ US Salernitana 1919; U.S. Sassuolo Calcio ↔ US Sassuolo Calcio; U.S. Cremonese ↔ US Cremonese.
- Ligue 1: Racing Club de Strasbourg Alsace ↔ RC Strasbourg Alsace; Troyes AC ↔ ES Troyes AC.
- Premier League: no alias discrepancy requiring a row-level mapping in this comparison.

## Important limits
- The comparison is restricted to 2022/23.
- A secondary financial report is not an official competition register; Serie A and Ligue 1 remain NOT_OFFICIALLY_VERIFIED despite exact list match.
- Official LaLiga and DFB evidence is season-specific but should be retained with exact source document and capture date in a later evidence ledger.
- No match, player, lineup, xG or pre-kickoff prediction fields were modified.
- No extracted membership rows were promoted into model inputs.

## Sources
- Premier League 2022/23 Annual Report: https://resources.premierleague.com/premierleague/document/2024/02/01/e8dee042-88c3-4d3b-8caf-294f681fcc99/PL_Annual-Report_2022-23_DIGITAL.pdf#page=47
- Premier League 2022/23 membership announcement: https://www.premierleague.com/en/news/2641586
- LaLiga 2022/23 season-specific LCPD document: https://assets.laliga.com/assets/2023/02/20/originals/2d18e5130d1a236fa704a4e0e544e8f8.pdf
- DFB Datencenter Bundesliga 2022/23: https://datencenter.dfb.de/ranglisten/bundesliga/2022-23
- Independent five-league financial report (Spain, Italy, France tables): https://gestio.coleconomistes.cat/MAILS/DOCS/finances-5-grans-lligues-de-futbol-europees-2022-23.pdf#page=14

## Decision
2022/23 cross-check is complete as a discrepancy-detection pass. PL, LaLiga and Bundesliga have official season-specific corroboration in the cited sources; Serie A and Ligue 1 remain secondary-source-only pending official corroboration.
Phase 1 remains HOLD. Continue with 2023/24, then 2024/25, 2025/26 and 2026/27.
