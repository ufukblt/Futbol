# V138 — OpenPlay selected as historical five-league shot-xG validation source
Audit date: 2026-12-14
Phase 1 remains ACTIVE / HOLD.

## Decision

Promote OpenPlay v0.1.0 from blocked candidate to **SELECTED HISTORICAL XG VALIDATION SOURCE**. It is the strongest newly verified open dataset for five-league shot-level xG coverage. It is not a 2026/27 live source.

## Verified coverage from the dataset README/release

- Premier League: 4,560 matches played; 4,556 with events (99.91%), seasons 2014/15–2025/26.
- La Liga: 4,560; 4,559 with events (99.98%).
- Serie A: 4,561; 4,549 with events (99.74%).
- Bundesliga: 3,672; 3,670 with events (99.95%).
- Ligue 1: 4,236; 4,229 with events (99.83%).
- Overall release: 26,536 matches with events, 41.6 million events, 669,404 shots with xG, 22 competitions.
- Snapshot includes 2025/26 complete; no 2026/27 season.
- Release tag: data-v0.1.0, published 2026-11-03.
- Release contains matches, shots, events by competition/season, lineups, player/team match stats, coverage.csv, known_gaps.csv, data_issues.csv and checksums.

## Fields and model suitability

- Shot-level xG is produced by Noah Bair's own xG model and summed to match/team/player figures.
- Team stats include xG, non-penalty xG, xG against and non-penalty xG against.
- Shot/event records include location and event context.
- Matches and lineups include starting formations and squad-level information.
- This creates an independent retrospective benchmark against XGMind, 11footy, PitchAPI and Sports Data Vault.

## Licence and constraints

- Release states CC BY 4.0; credit "openplay (Noah Bair)".
- Attribution must be preserved in internal documentation and any publication/redistribution.
- Underlying event-source terms remain a separate consideration, especially for a commercial product.
- No raw data or release assets have been downloaded into our project in this step. No checksum or row-level validation has been performed yet.
- The previous V128 HTTP 404 was for a guessed asset URL, not proof that the release is unavailable. The official release page now confirms a data-v0.1.0 release and lists checksums and data assets.

Official sources:
- README/coverage: https://github.com/nlbair/openplay
- Release: https://github.com/nlbair/openplay/releases
- Data dictionary: https://github.com/nlbair/openplay/blob/main/DATA_DICTIONARY.md
- Downloader implementation (confirms release tag and checksum-driven asset discovery): https://github.com/nlbair/openplay-py/blob/main/src/openplay/_data.py

## Integration policy

1. Download the official release assets via the release's asset list; do not guess asset URLs.
2. Verify every file against checksums.json/SHA256SUMS.txt.
3. Load coverage.csv, known_gaps.csv and data_issues.csv before using match rows.
4. Preserve the provider's own match IDs and map to canonical match IDs only via a separate crosswalk.
5. Filter target fixtures chronologically: every historical feature match must finish before the target kickoff.
6. Exclude known gaps and data issues according to explicit quality policy; never silently impute.
7. Do not combine OpenPlay xG values with other provider xG fields.
8. Run independent comparison against the 529-match canonical workbook and against other xG providers, reporting per-league/per-season coverage and scoreline differences.
9. No coefficient changes until separate walk-forward tests prove incremental value.

## Regression

V137 registry/report update workflow run 49328807411 completed successfully. V138 registry update was committed; its CI run is pending at time of report creation.

## Status

- OpenPlay: selected for historical shot-level xG audit/training candidate.
- OpenPlay 2026/27/live feed: unavailable in this release.
- Sports Data Vault: conditional research candidate only; no download.
- XGMind: restricted research only pending provenance/rights.
- 11footy: non-commercial historical source only.
- PitchAPI: internal-only pending betting integration clarification.
- Phase 1: ACTIVE / HOLD; no unverified provider has been activated.
