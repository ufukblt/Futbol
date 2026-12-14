# PHASE 1 — 2025/26 five-league roster audit (V108)
Date: 2026-12-14

## Dataset rows inspected
Source: pinned OpenFootballBase extraction, workflow run 49279715373, CSV `club_competition_membership.csv`.
2025/26 count: 96 rows — PL 20, LaLiga 20, Bundesliga 18, Serie A 20, Ligue 1 18.
All five groups are present and counts match expected league sizes. This is a structural check, not a statement that the publisher's upstream sources are fully licensed for model training.

## Season-specific reference comparison

### Premier League — 20/20
- Official Premier League 2025/26 table page lists all 20 clubs and 38 matches.
- Exact membership set agrees with the extracted club list after removing name suffixes such as “F.C.” and using the canonical Wolves label for Wolverhampton Wanderers.
- Evidence: official PL table https://www.premierleague.com/en/tables/premier-league/2025-26
- Supporting report: https://www.premierleague.com/en/news/4668605/everything-thats-been-decided-in-2025-26-premier-league/

### LaLiga — 20/20
- Official LaLiga Matchday 38 results list all 20 clubs in the 2025/26 season.
- Extracted set matches after explicit aliases: Athletic Bilbao/Athletic Club; Atlético Madrid/Atlético de Madrid; Celta de Vigo/Celta; Real Madrid CF/Real Madrid; RCD Espanyol/RCD Espanyol de Barcelona.
- Evidence: https://www.laliga.com/en-GB/laliga-easports/results/2025-26/gameweek-38

### Serie A — 20/20
- Official Lega Serie A Communicato Ufficiale no. 199, dated 25 May 2026, lists the final 2025/26 classification with all 20 clubs.
- Extracted set matches after normalizing official short labels: Inter Milan/INTER; AC Milan/MILAN; ACF Fiorentina/FIORENTINA; US Cremonese/CREMONESE; U.S. Sassuolo Calcio/SASSUOLO; Pisa SC/PISA; etc.
- Evidence: https://images.legaseriea.it/image/private/fl_attachment/prd/qh1hx4kdoeqm5bxyn9lo.pdf

### Ligue 1 — 18/18
- Extracted 18-club set matches the 2025/26 final table published by RSSSF.
- Evidence is secondary, not an official LFP full roster register. Keep official verification status open.
- Reference: https://www.rsssf.org/tablesf/fran2026.html
- L'Équipe final table independently shows the same 18-club cohort: https://www.lequipe.fr/Football/ligue-1/saison-2025-2026/page-classement-equipes/general

### Bundesliga — 18/18
- Extracted 18-club set matches RSSSF's 2025/26 final table.
- A second independent table source reports 18 clubs and the same cohort, but is not the league organizer.
- Official Bundesliga site result retrieved during this pass displayed current 2026/27 standings, not historical 2025/26. Do not use it as historical proof.
- References: https://rsssf.org/tablesd/duit2026.html and https://www.leaguecomparison.com/bundesliga/table/2025-26/
- Status remains secondary-source corroborated, official full-list evidence still required.

## Evidence summary
- Official season-specific full-list evidence: Premier League, LaLiga, Serie A.
- Secondary full-list corroboration only: Bundesliga, Ligue 1.
- All 96 source rows are accounted for at the membership-set level; no row is promoted to VERIFIED beyond the evidence tier described above.
- Exact official provider IDs, matchday squad membership, player eligibility, and rights to use the source data for model training are outside this roster audit.

## Decision
2025/26 structural and set comparison complete. PL, LaLiga, Serie A have official season-specific corroboration; Bundesliga and Ligue 1 remain secondary-only.
No prediction inputs, xG data, workbook, coefficients, or forecast locks modified.
Next: 2026/27 current-season membership audit. Then continue unresolved Phase 1 blockers: XGMind upstream provenance and model-training rights, OpenPlay asset issue, PitchAPI pre-kickoff xG capture, private workbook storage, 100 prospective locks, and three chronological walk-forward windows per league.
Phase 1 remains HOLD.
