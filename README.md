# Futbol Model — keyless data collection (V1)

This repository provides a keyless daily collection layer for the five major European leagues.

## Collects
- 2026/27 fixtures and completed-results CSVs for Premier League, La Liga, Bundesliga, Serie A and Ligue 1.
- UTC retrieval timestamp, source URL, row count, columns, byte count and SHA-256 for each fetched file.
- Immutable dated snapshot folders plus `data_snapshots/latest.json`.

## Does not collect
xG, confirmed lineups, injuries/suspensions, bookmaker odds or player availability. It does not estimate missing values or modify historical forecasts/results.

## Automation
GitHub Actions runs daily at 05:25 UTC and can also be started manually from Actions. No API key or secret is required.

## Source and restrictions
Source: [open-matchday](https://github.com/oladeeayo/open-matchday), 2026/27 CSV files. Upstream states informational/non-commercial use with attribution; provider rights may also apply. Review upstream DISCLAIMER.md before wider reuse.

## Integrity
Blank means unavailable, never zero. Every downloaded source file is retained with SHA-256 and retrieval time. Failed downloads are recorded as UNAVAILABLE. This layer is separate from the canonical 529-match workbook and never overwrites it.
