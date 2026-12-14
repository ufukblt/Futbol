# V125 — XGMind independent historical results reconciliation
Audit date: 2026-12-14 UTC
Repository: ufukblt/Futbol
Workflow run: https://github.com/ufukblt/Futbol/actions/runs/49312733825
Artifact ID: 16764302637
Artifact SHA-256: 496286ab85fe927c73a724325909ffefd9765a13d9736386c8fe19d0d4e7df77

## Execution result
- GitHub Actions job completed successfully.
- Downloaded and hashed three independent raw files.
- Football Charts result archive: 76,991 rows; 9,800,279 bytes; SHA-256 `08d1a0863d703550fe6e7fb1ef9faed4ea3cea95c664012373b1a1e1f159be10`.
- World Football Database ZIP: 114,654 rows in its matches file; 1,394,931 bytes; SHA-256 `cdaa881c3e5816bc729d7e0f2050644899f4092f007099f55aa418ec11eaddb8`. This matches the published Hugging Face file SHA-256.
- XGMind source CSV: 25,596 rows across competitions; 4,363,069 bytes; SHA-256 `705ea2c9d484356ec9b7afebb23986dfa075142d2b37a6a8781aa5c7518c2a9a`.
- XGMind comparisons were strictly scoped by country and competition to avoid the ambiguous generic labels (for example, Italy Serie A versus Brazil Serie A).
- Team names were normalized using explicit aliases only; no fuzzy matching. Candidate match required same home/away order and date within +/-1 day.

## Five-league reconciliation against Football Charts
The Football Charts archive contains the three completed seasons 2023/24, 2024/25 and 2025/26 for the five target competitions. XGMind contains additional partial 2022/23 and 2026/27 slices. Those outside-overlap rows are not counted as failed matches.

| Competition | Football Charts reference rows | Unique XGMind matches | Equal scores | Remaining reference rows |
|---|---:|---:|---:|---:|
| Premier League | 1,140 | 1,139 | 1,139 | 1 |
| La Liga | 1,140 | 1,139 | 1,139 | 1 |
| Bundesliga | 919 | 918 | 917 | 1 |
| Serie A | 1,140 | 1,139 | 1,139 | 1 |
| Ligue 1 | 921 | 918 | 918 | 3 |

### Remaining reference rows and adjudication
- Premier League: Wolves 1-1 Fulham, 2026-05-17. This is a valid official Premier League match confirmed by the Premier League match report. It is absent from the XGMind archive; treat as one missing XGMind result row, not a score error. Reference: https://www.premierleague.com/en/news/4660091/report-wolves-1-1-fulham
- La Liga: Barcelona 3-1 Real Betis, 2026-05-17. Valid official La Liga match confirmed by the league match page. It is absent from XGMind; treat as one missing XGMind result row. Reference: https://www.laliga.com/partido/temporada-2025-2026-laliga-ea-sports-fc-barcelona-real-betis-37
- Bundesliga: Wolfsburg 0-0 Paderborn, 2026-05-21. This is a relegation playoff, not a regular-season Bundesliga fixture. Exclude from regular-season match coverage denominator. Reference: https://www.bundesliga.com/en/bundesliga/matchday/2025-2026/descenso/vfl-wolfsburg-vs-sc-paderborn-07/liveticker
- Serie A: Fiorentina 3-0 Inter, 2025-02-06. Valid official Serie A match confirmed by Lega Serie A and Inter. It is absent from XGMind; treat as one missing XGMind result row. References: https://img.legaseriea.it/vimages/67a5358b/2024-25_A_UNICO_UNI_14_FIOINT.pdf#page=9 and https://www.inter.it/en/match_center/5261/fiorentina-inter
- Ligue 1: Red Star 2-3 Rodez (2026-05-12), Saint-Etienne 0-0 Nice (2026-05-26), and Nice 4-1 Saint-Etienne (2026-05-29). These are Ligue 2 promotion/relegation playoffs and Ligue 1 relegation playoff ties, not regular-season Ligue 1 fixtures. Exclude from regular-season coverage denominator. Official competition schedule: https://ligue1.com/fr/articles/l1_article_4966-programmation-tv-des-play-offs-et-des-barrages-de-ligue-2-bkt-2526

## Score disagreement adjudication
One Bundesliga score difference was found:
- XGMind: Union Berlin 1-1 Bochum, 2024-12-14 (played score).
- Football Charts: Union Berlin 0-2 Bochum (awarded score).
- Bundesliga official match page explains that the match ended 1-1 on the pitch and was later awarded 0-2 to Bochum by the DFB.
- Classification: `ADMINISTRATIVE_AWARD`, not an unexplained score error. Preserve played score and awarded result as separate fields; do not overwrite either.
- Official reference: https://www.bundesliga.com/en/bundesliga/matchday/2024-2025/14/1-fc-union-berlin-vs-vfl-bochum-1848/chunk-GM5XRSZV.js

No unexplained score disagreements remain in the five-league comparison.

## Independent secondary Premier League check
World Football Database contains 733 Premier League rows in its open subset. 623 XGMind rows had a unique team/date match in that subset; no score disagreements were found. This is an additional subset check, not a complete Premier League archive and not a five-league reference.

## Decision
- Historical match identity and result reconciliation: PASS WITH EXPLICIT EXCEPTIONS for the 2023/24–2025/26 overlapping regular-season fixtures represented in the independent reference archive.
- Three valid regular-season reference fixtures are missing from XGMind (one each in Premier League, La Liga and Serie A).
- Bundesliga's single score difference is explained by the official DFB administrative award.
- Playoff rows are explicitly excluded from regular-season denominators.
- This does **not** validate XGMind xG values, xG methodology, shot-level accuracy, pre-kickoff observation timing, source upstream provenance, or commercial/model-training rights.
- Keep XGMind candidate data quarantined from production model inputs pending the remaining xG, point-in-time, and rights gates.
- No source blending, coefficient changes, forecast promotion, or Phase 2/3 transition.
