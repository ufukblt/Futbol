# V124 — Historical XGMind reconciliation: independent results-source readiness
Date: 2026-12-14
Project: ufukblt/Futbol
Status: IN PROGRESS — no XGMind rows promoted; Phase 1 remains HOLD.

## Purpose
Prepare a reproducible, provider-independent match reconciliation for XGMind historical rows against independent result archives. This checkpoint does not claim that the underlying CSV files have been downloaded or that any match-level comparison has passed.

## Current XGMind candidate baseline
Source: V123 live re-audit.
- Raw XGMind archive: 7,601 rows.
- Known foreign-competition quarantine: 882.
- Candidate-clean population: 6,719.
- Candidate-clean league-season counts:
  - Premier League: 2022 partial 193; 2023 380; 2024 380; 2025 379; 2026 partial 100.
  - La Liga: 2022 partial 211; 2023 380; 2024 380; 2025 379; 2026 partial 119.
  - Bundesliga: 2022 partial 171; 2023 306; 2024 306; 2025 306; 2026 partial 81.
  - Serie A: 2022 partial 201; 2023 380; 2024 379; 2025 380; 2026 partial 110.
  - Ligue 1: 2022 partial 190; 2023 306; 2024 306; 2025 306; 2026 partial 90.
- 2022 group starts in January 2023; it is not a complete 2022/23 season.
- 2026 group is a partial 2026/27 season.
- V123 found structural checks passing but did not prove historical competition authenticity, xG accuracy, upstream rights, or pre-kickoff capture.

## Independent results sources identified
### A. Football Charts Zenodo — results and goal timing
- DOI: https://doi.org/10.5281/zenodo.23348754
- Dataset title: Football Match Results and Goal Timing, 92 Leagues (2023–2026), version 2026.10.
- Public catalog description: 76,991 completed matches across 92 competitions and 42 countries; February 2023–July 2026.
- Licence: CC BY 4.0.
- Relevant fields: country, league, season, match_date, kickoff_utc, home_team, away_team, half-time/full-time results, goals and goal times.
- Use: independent match identity/result cross-check for overlapping seasons only.
- Limits: does not cover the first half of 2022/23 or 2026/27; does not provide xG; provider dataset counts do not prove match-level overlap until the asset is downloaded and checked.
- Catalog evidence: https://datasetcatalog.nlm.nih.gov/dataset?q=0003372451

### B. World Football Database open subset
- DOI: https://doi.org/10.5281/zenodo.24420784
- Public catalog description: 114,654 results across 57 competitions, 1888/89–2025/26.
- Licence: CC BY 4.0; only CC0 upstream rows included, with per-row upstream source and licence fields.
- Use: additional independent result cross-check where the target competition and season are explicitly present.
- Limits: selected European domestic coverage; do not assume complete five-league coverage. Match-level coverage must be inspected from the actual release.
- Catalog evidence: https://datasetcatalog.nlm.nih.gov/dataset?q=0003494841

### C. Football Charts coverage CSV
- URL: https://www.football-charts.com/xg-data/coverage.csv
- Previously downloaded and hashed in V118: SHA-256 594c9810ca33bf525918d18e24df119904e7c6683c0e74568bc11cd7af06685c.
- This is aggregate provider coverage, not an independent match list and not sufficient to validate XGMind match rows.
- Keep separate from the Football Charts Zenodo results dataset and from its paid xG feed.

## Reconciliation protocol (required before any pass)
1. Download each independent result archive from its official Zenodo record; record release/version, retrieval UTC, byte size and SHA-256.
2. Preserve the original archive untouched; create a derived QA copy only.
3. Normalize team names only through explicit, season-specific aliases. No fuzzy matching or silent transliteration.
4. Build a canonical key using country, competition, season, UTC kickoff/date, home team and away team. Keep date-only candidates separate from exact UTC matches.
5. Compare XGMind candidate rows against each independent archive separately; do not combine source datasets.
6. Report per league-season: XGMind count, reference count, exact matches, date-shift candidates, team-alias candidates, unmatched XGMind rows, unmatched reference rows, duplicate keys and score disagreements.
7. Investigate postponed/rescheduled fixtures and neutral-site/competition edge cases manually against official league match pages.
8. Quarantine only rows with explicit evidence. Do not delete or rewrite raw XGMind rows.
9. A result/fixture match does not validate xG values, xG methodology, rights, or pre-kickoff observation timing.

## Season boundaries and coverage policy
- Treat XGMind season_year=2022 as a partial calendar-year slice, not a complete 2022/23 season.
- For the Football Charts Zenodo archive, only compare matches inside its actual 2023-02 to 2026-07 range.
- For 2026/27, use official league fixture/result archives or a separately versioned source; do not infer coverage from 2025/26.
- For 2022/23 matches before February 2023, obtain a separate reference source; never mark missing matches as source errors solely because the 2023–2026 archive does not contain them.

## Immediate next technical action
Retrieve the two Zenodo release file manifests and assets; validate hashes; inspect schemas and exact competition-season coverage; then run the match-key reconciliation. The current execution environment did not provide a verified local copy of either dataset in this checkpoint, so no match-level comparison is claimed.

## Phase 1 decision
XGMind: STRUCTURAL CHECKS PASSED; HISTORICAL MATCH AUTHENTICITY NOT YET PASSED; RIGHTS UNVERIFIED; PRE-KICKOFF TIMING UNVERIFIED.
No production promotion, no xG-provider blending, no model coefficient changes, no Phase 2/3 transition.
