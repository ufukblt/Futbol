# V142 — OpenPlay schema audit and StrikerAPI feature gating
Audit date: 2026-12-14
Phase 1: ACTIVE / HOLD.

## OpenPlay schema finding
The official data dictionary establishes that OpenPlay includes more than a raw shot table:
- shots.parquet: 669,404 shot rows with shot-level xG and shot context.
- player_match_stats.parquet: 775,994 player-match rows; xG, npxG, xg_against and npxg_against fields are present.
- team_match_stats.parquet: 53,094 team-match rows; xG against and npxG against are available.
- lineups.parquet: 1,068,162 squad-player rows.
- matches.parquet: 26,547 match rows.
- events: 41.6m rows; xG is populated only for shot events, around 2% of all event rows. This is expected sparsity, not missing xG on every pass/tackle.
- coverage.csv: 165 competition-season rows.
- known_gaps.csv: 1,606 rows across the full release.
- data_issues.csv: 69 rows with score mismatch, incomplete lineup or few-events flags.
Five target league event coverage: PL 4,556/4,560; La Liga 4,559/4,560; Serie A 4,549/4,561; Bundesliga 3,670/3,672; Ligue 1 4,229/4,236.

Important: OpenPlay is a post-match historical snapshot. Its matches.scraped_at field records source-page capture time, not a pre-kickoff prediction snapshot. Never use it as a target match's pre-match data. For xGA, prefer the provided xg_against/npxg_against fields after checking their team/opponent orientation; independently reconcile them against opponent shot sums. Do not assume a native xGA field was absent; the data dictionary explicitly includes it.

Release and dictionary: https://github.com/nlbair/openplay/releases ; https://github.com/nlbair/openplay/blob/main/DATA_DICTIONARY.md

## OpenPlay release integrity
The release provides checksums.json and SHA256SUMS.txt and has a reproducible reader package. The data release assets themselves have not yet been downloaded or hashed in our runtime. GitHub release asset access returned 404 through the connected GitHub fetch route, so no fabricated download or checksum verification is recorded. A public third-party catalog reports about 941 MB for the release; treat that as an estimate until the official asset manifest is retrieved.

## StrikerAPI gate
Use xg_point_in_time for historical walk-forward backtests only. Ordinary xG is revalued when its location model is refit and is not an as-of value. Lineups are announced team sheets, not probable lineups; keep them distinct from LeagueSpy. Since StrikerAPI overwrites corrected records and does not provide per-record revision history, archive every response privately with query, retrieved_at, endpoint, league, season and SHA-256.

Provider rights permit own-model training and derived commercial outputs while the account is open, but no league rights are granted and raw data/feed redistribution is prohibited. Upstream source list is not published. No key/live response exists yet.

## Footiqo free dataset status correction
The 0-euro Big Five product page advertises a complete 2025/26 Excel file. However the general terms distinguish free samples from licensed/premium datasets and direct downloads to the Dataset Licence & Data Access Policy. Premium datasets are expressly licensed for ML/predictive modelling; this does not automatically prove that the free full-season offer inherits the same licence. Keep it conditional pending exact free-product licence confirmation. The general free football-data page also offers a separate Excel sample, which is a sample and not the complete season.

Sources: https://footiqo.com/product/free-big-five-football-database-2025-26-season/ ; https://footiqo.com/terms-of-use/ ; https://footiqo.com/football-data/ ; https://footiqo.com/premium/premium-football-database/

## Immediate next steps
1. Obtain StrikerAPI free API credentials through an authorized account; no key is assumed. Smoke-test only 1-2 requests per league and use get_data_status first if key is supplied through the authorized connection.
2. Obtain the official OpenPlay release asset manifest. If GitHub asset delivery remains inaccessible, do not mark dataset download complete; keep the exact asset blocker and use the official repository's reader package as the supported download path when an authorized GitHub token/runtime is available.
3. Obtain Footiqo's exact free full-season file terms and file; if the only available item is the sample, label it sample-only.
4. Once data is present, hash and compare to the canonical 529-match workbook; no synthetic records.

No raw dataset downloaded, no API key connected, no data rows ingested, no model coefficients changed. This report narrows schema and leakage controls only.