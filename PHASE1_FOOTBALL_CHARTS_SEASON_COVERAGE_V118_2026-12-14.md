# V118 — PHASE 1 FOOTBALL CHARTS SEASON COVERAGE CSV AUDIT
Date: 2026-12-14
Repository: ufukblt/Futbol

## Evidence
- GitHub Actions run: 49285055509
- Job: 151637436545 — completed SUCCESS.
- Source page: https://www.football-charts.com/xg-data
- Downloaded CSV: https://www.football-charts.com/xg-data/coverage.csv
- Counted date in CSV: 2026-12-13
- CSV: 949 rows, 11 columns, 64,844 bytes.
- CSV SHA-256: 594c9810ca33bf525918d18e24df119904e7c6683c0e74568bc11cd7af06685c
- Sanitized run artifact: 16749897690 (14-day retention); report captured the five-league season rows.
- This report uses only the five top-flight competitions (not Spain's LaLiga2, Germany's 2. Bundesliga, or women's leagues).

## Five top-flight league counts from CSV
Counts are match rows; "both_xg" means both teams' xG exists. 2026-27 is a live/incomplete season count at the CSV's 2026-12-13 snapshot, not a final-season coverage percentage.

| League | Season | Results | Both xG | Closing 1X2 | Both xG + closing 1X2 |
|---|---:|---:|---:|---:|---:|
| Premier League | 2022-23 | 380 | 380 | 380 | 380 |
| Premier League | 2023-24 | 380 | 380 | 380 | 380 |
| Premier League | 2024-25 | 380 | 380 | 380 | 380 |
| Premier League | 2025-26 | 380 | 380 | 380 | 380 |
| Premier League | 2026-27* | 144 | 144 | 144 | 144 |
| LaLiga | 2022-23 | 380 | 380 | 380 | 380 |
| LaLiga | 2023-24 | 380 | 380 | 379 | 379 |
| LaLiga | 2024-25 | 380 | 380 | 380 | 380 |
| LaLiga | 2025-26 | 380 | 380 | 380 | 380 |
| LaLiga | 2026-27* | 157 | 157 | 157 | 157 |
| Bundesliga | 2022-23 | 306 | 306 | 306 | 306 |
| Bundesliga | 2023-24 | 306 | 306 | 306 | 306 |
| Bundesliga | 2024-25 | 306 | 306 | 306 | 306 |
| Bundesliga | 2025-26 | 308 | 306 | 308 | 306 |
| Bundesliga | 2026-27* | 114 | 114 | 114 | 114 |
| Serie A | 2022-23 | 380 | 380 | 380 | 380 |
| Serie A | 2023-24 | 380 | 380 | 380 | 380 |
| Serie A | 2024-25 | 380 | 379 | 380 | 379 |
| Serie A | 2025-26 | 380 | 380 | 380 | 380 |
| Serie A | 2026-27* | 144 | 144 | 144 | 144 |
| Ligue 1 | 2022-23 | 380 | 380 | 380 | 380 |
| Ligue 1 | 2023-24 | 306 | 306 | 306 | 306 |
| Ligue 1 | 2024-25 | 306 | 306 | 306 | 306 |
| Ligue 1 | 2025-26 | 310 | 305 | 310 | 305 |
| Ligue 1 | 2026-27* | 123 | 123 | 123 | 123 |

`*` Current/incomplete season snapshot. The CSV also contains older result seasons without xG; the source's xG page states team xG starts in 2022 and varies by league/season. The CSV does not establish shot-level xG.

## Decision
- Football Charts is now technically verified as a downloadable league/season coverage source.
- The source states that match-level team xG and match statistics require a paid plan; the free key is limited to current + previous season and does not include the per-match stats object. Historical xG starts in 2022 and no shot-by-shot/player xG is supplied.
- Therefore it is a conditional candidate for five-league team xG/results/closing odds, not a free xG source and not a shot-level xG source.
- Rights must be assessed separately: published plan terms distinguish personal/research use from commercial API use. Do not assume a commercial API subscription grants model-training or raw-data redistribution rights; obtain written clarification before production/betting use.
- Source page: https://www.football-charts.com/xg-data
- Stats page: https://www.football-charts.com/match-statistics
- Plans: https://www.football-charts.com/football-api-pricing

## OpenPlay retrieval status
- Same workflow run completed its OpenPlay step without stopping the job, but OpenPlay status was BLOCKED: HTTP 404.
- The Python package's supported reader resolves the data release through GitHub Releases API. The direct GitHub API lookup for nlbair/openplay tag data-v0.1.0 also returned 404 in this audit.
- No OpenPlay data files were downloaded, no checksums were verified, and no Supabase ingestion was performed. Earlier README/release metadata claims are not treated as verified file contents.
- Next action: contact the publisher / verify the release tag and asset visibility, then retry through the supported reader. Do not bypass the published checksums.

## Phase 1 status
OPEN. This audit closes the technical CSV discovery and league-season coverage extraction subtask only. It does not close source rights, PIT capture, model locking, 100 prospective locks (20 per league), or three chronological walk-forward windows per league.
