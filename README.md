# Futbol Model — keyless data collection (V1)

This repository provides a keyless daily collection layer for the five major European leagues.

## Collects
- 2026/27 fixtures, completed-results and goal-event CSVs for Premier League, La Liga, Bundesliga, Serie A and Ligue 1.
- UTC retrieval timestamp, source URL, row count, columns, byte count and SHA-256 for each fetched file.
- Immutable dated snapshot folders plus `data_snapshots/latest.json`. Goal-event files provide match date, teams, goal minute, running score (when supplied) and scorer (when supplied).

## Does not collect
xG, confirmed lineups, injuries/suspensions, bookmaker odds or player availability. It does not estimate missing values or modify historical forecasts/results.

## Automation
GitHub Actions runs daily at 05:25 UTC and can also be started manually from Actions. No API key or secret is required.

## Source and restrictions
Source: [open-matchday](https://github.com/oladeeayo/open-matchday), 2026/27 CSV files. Upstream states informational/non-commercial use with attribution; provider rights may also apply. Review upstream DISCLAIMER.md before wider reuse.

## Integrity
Blank means unavailable, never zero. Every downloaded source file is retained with SHA-256 and retrieval time. Failed downloads are recorded as UNAVAILABLE. This layer is separate from the canonical 529-match workbook and never overwrites it.

## Independent ESPN mirror (V1)
- `collect_espn_scoreboard.py` fetches scoreboard JSON for the same five leagues for today through the next 14 calendar days (75 requests per daily run).
- Raw JSON is retained per retrieval timestamp; event index stores only source-provided event ID, kickoff, status, team names/IDs and scores.
- This is a second fixture/status source, not a confirmed lineup, injury, odds or xG feed.
- `test_espn_collector.py` tests league mapping, date-window size and conservative event normalization.
- GitHub Actions now runs both collectors daily; it still requires the workflow to execute successfully before live coverage is considered operational.
- ESPN endpoint reference: `https://site.api.espn.com/apis/site/v2/sports/soccer/{league}/scoreboard?dates=YYYYMMDD`; league slugs: eng.1, esp.1, ger.1, ita.1, fra.1.

## Cross-source fixture reconciliation (V1)
- `reconcile_fixtures.py` compares Open-Matchday upcoming fixtures with ESPN events in the same 15-day window.
- Team names are normalized for case, accents and punctuation only. No fuzzy or guessed aliases are auto-accepted.
- A unique home/away pair within +/-1 calendar day is marked MATCHED; multiple candidates are AMBIGUOUS; other rows remain unmatched.
- Open-Matchday kickoff time is documented as fixed UTC+1 (CET-1 convention); the report records the computed minute difference against ESPN UTC for review.
- The report never changes source data or forecasts. It is a QA report, not an automatic correction layer.
- Workflow runs the reconciliation after both source collectors and commits reports under `reconciliation_reports/`.
