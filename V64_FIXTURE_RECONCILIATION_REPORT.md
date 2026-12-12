# V64 Fixture Reconciliation Report

V64 adds `openfootball_reconciliation.py` and a source-specific alias registry. The CLI emits separate fixture-reconciliation and score-conflict JSON reports. The CLI writes separate fixture-reconciliation and score-conflict JSON reports. The reconciler requires exact league, date and home/away team identity, uses explicit aliases only, and separately labels score conflicts, ambiguous duplicates, unmatched rows and stale-source records. It never overwrites canonical source data.

The reviewed alias crosswalk is intentionally limited to a small set of Premier League variants; it is not a complete five-league alias registry. The latest inspected OpenFootball 2026/27 upstream files had last changed on 2026-09-22 and fail the 72-hour freshness gate. Therefore the new reconciler correctly blocks them from verifying current fixtures/results.

The 2026-12-12 source-quality snapshot had 1,752 fixtures across five leagues, 11,126 normalized observations, zero orphan observations and zero invalid/missing observation timestamps. ESPN reconciliation had 90 fixtures matched and 1,662 outside the comparison window; the latter are not failed identity matches.

No complete five-league OpenFootball↔Open-Matchday reconciliation count is claimed.
