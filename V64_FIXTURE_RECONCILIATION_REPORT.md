# V64 Fixture Reconciliation Report

V64 adds `openfootball_reconciliation.py` and a source-specific alias registry. The CLI emits separate fixture-reconciliation and score-conflict JSON reports.

## Reconciliation rules
- Both OpenFootball upstream commit age and Open-Matchday retrieval snapshot age must be timezone-aware and no older than 72 hours.
- Exact league, date and home/away team identity is required.
- Only explicit source-specific aliases are accepted; no fuzzy auto-join.
- Ambiguous duplicates, unmatched rows and score conflicts remain separate statuses.
- No source overwrites canonical records.
- Stale, unknown or future snapshots cannot verify fixtures or scores.

## Current coverage and limits
The reviewed alias crosswalk is intentionally limited to a small set of Premier League variants; it is not a complete five-league alias registry. The latest inspected OpenFootball 2026/27 upstream files had last changed on 2026-09-22 and fail the 72-hour freshness gate. Thus current OpenFootball rows are blocked from verification.

The 2026-12-12 normalized source-quality snapshot had 1,752 fixtures, 11,126 observations, zero orphan observations and zero invalid/missing observation timestamps. ESPN reconciliation had 90 matched fixtures; 1,662 fixtures were outside the comparison window, not failed identity matches.

No complete five-league OpenFootball↔Open-Matchday reconciliation count is claimed. The V64 CLI has not yet been executed against a fresh eligible OpenFootball snapshot.
