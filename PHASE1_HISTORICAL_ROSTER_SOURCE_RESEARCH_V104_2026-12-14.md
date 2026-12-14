# PHASE 1 — Historical roster corroboration research (V104)
Date: 2026-12-14

## Scope
Continued the 482-row OpenFootballBase cross-check by testing whether public league pages expose historical season standings and by identifying independent 2022/23 reference tables. No roster row was promoted to VERIFIED in this pass.

## Primary-source availability test
- Premier League: official 2022/23 annual report indexed with all 20 official club crests. URL: https://resources.premierleague.com/premierleague/document/2024/02/01/e8dee042-88c3-4d3b-8caf-294f681fcc99/PL_Annual-Report_2022-23_DIGITAL.pdf#page=47
- LaLiga: historical-looking query `?season=2022` resolved in the indexed page to a 2026/27 standings page. Not accepted as 2022/23 evidence.
- Bundesliga: historical-looking query `?season=2022-2023` resolved in the indexed page to 2026/27 standings. Not accepted as 2022/23 evidence.
- Lega Serie A: current standings endpoint returned 2026/27; no season selector was evidenced in the retrieved content. Not accepted as 2022/23 evidence.
- Ligue 1: retrieved official Ligue1.com page showed current standings, not 2022/23. Not accepted as 2022/23 evidence.

## Independent secondary cross-check references identified for 2022/23
These are useful independent comparison references, but are NOT official league sources and cannot alone promote rows to VERIFIED:
- England: RSSSF 2022/23 final table — https://www.rsssf.org/tablese/eng2023.html
- Spain: RSSSF 2022/23 final table — https://www.rsssf.org/tabless/span2023.html
- Germany: RSSSF 2022/23 final table — https://www.rsssf.org/tablesd/duit2023.html
- Italy: RSSSF 2022/23 final table — https://www.rsssf.org/tablesi/ital2023.html
- France: RSSSF 2022/23 final table — https://www.rsssf.org/tablesf/fran2023.html

## What this establishes
- Historical final-table references exist for all five leagues for 2022/23.
- Premier League has a strong official 2022/23 season document listing its 20 clubs.
- Some current official standings pages do not return historical standings even when a season query is supplied; do not assume query parameters are honored.
- This is a source-discovery pass, not a completed 482-row club-name reconciliation. No false claim of official verification.

## Next actions
1. Find official season-specific club/competition pages or official season PDFs for LaLiga, Bundesliga, Serie A, Ligue 1, and remaining seasons.
2. Use RSSSF and other independent sources as discrepancy detectors only.
3. Normalize club aliases in a separate reconciliation table, retaining original source names and exact evidence.
4. Only promote a league-season list when official evidence independently confirms all participants; otherwise retain UNVERIFIED.
5. Keep 482-row cross-check separate from prediction inputs.

## Gate
Phase 1 remains HOLD. No Phase 2/3 transition.
