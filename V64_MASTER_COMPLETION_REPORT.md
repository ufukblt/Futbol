# V64 Master Completion Report

Date: 2026-12-13  
Status: **PARTIALLY COMPLETE / HOLD**  
Branch: `v64-full-system-completion`  
Draft PR: https://github.com/ufukblt/Futbol/pull/3

## Executive result

V64 implementation has started on a branch stacked on V63. The first engineering package is implemented and validated: conservative OpenFootball ↔ Open-Matchday reconciliation, explicit source-scoped aliases, stale-source blocking, an isolated venue-aware model challenger, and regression coverage.

This is not a complete production system. The main remaining constraints are external provider credentials/rights, stale upstream OpenFootball data, missing private canonical workbook in the public runner, no verified live xG/lineup/injury/odds records, and zero genuine prospective locks.

## Completed in this V64 increment

- Created branch `v64-full-system-completion` from the latest V63 PR head.
- Added `openfootball_reconciliation.py`.
- Added `migrations/001_v64_core_schema.sql`: normalized relational schema for fixtures, provenance, xG, odds, lineups, player availability, models, predictions, locks and audits; lock/audit immutability triggers.
- Added `v64_database.py` with SQLite initialization, integrity check, atomic backup and restore helpers; backup/restore tests are included in CI.
- Added database-level temporal triggers: prediction and input snapshot must predate kickoff, snapshot must predate prediction, and lock must occur after prediction but before kickoff.
- Added `test_v64_database_schema.py` for foreign keys, NULL xG preservation and immutable locks.
- Added `xg_source_registry_v64.json`, `odds_source_registry_v64.json` and `V64_DATA_DICTIONARY.md`.
- Added separate fixture-reconciliation and score-conflict report outputs.
- Added `scoreline_engine_v64.py` with independent Poisson, Dixon-Coles and bivariate Poisson score distributions, top-1/3/5, 1X2, totals, BTTS and goal-difference outputs; challenger remains unpromoted and confidence unassigned.
- Added mathematical-consistency tests for probability mass, model constraints, top-score summaries and per-match scoring metrics.
- Added `team_alias_registry_v64.json` with a limited, explicit Premier League crosswalk.
- Added tests for exact matches, score conflicts, stale-source blocking, ambiguity and unapproved aliases.
- Added `venue_aware_model_candidate.py` as a separate challenger; baseline model code and weights are unchanged.
- Added six venue-aware challenger tests.
- Added V64 baseline, source/license, fixture, xG, lineup, odds, model, score, stats-model, lock, QA, release and blocker reports.
- Added new tests to GitHub Actions.

## Validation evidence

- Latest CI run: https://github.com/ufukblt/Futbol/actions/runs/49038690604
- Result: 104 tests passed, including the SQLite schema/immutability tests and V64 reconciliation tests.
- Result: 104 tests passed.
- The tests are unit/regression tests using controlled fixtures and mocks. They do not establish live provider coverage, predictive performance, or profitability.

## Not completed / blocked

- Fresh OpenFootball upstream 2026/27 data: last inspected file commit 2026-09-22; source is stale.
- Full five-league alias crosswalk: only a small reviewed PL subset is added.
- Live provider xG, odds, lineup, injury and availability: no verified records in normalized public snapshot.
- StrikerAPI: owner-managed private API key and credit budget required.
- PitchAPI: betting-purpose permission needs written clarification.
- Canonical private workbook execution and V26 parity: not verified in public runner.
- Genuine prospective locks: 0.
- Corner/card/shot models: no separately validated production model.
- Venue-aware challenger: implemented but NOT_EVALUATED and not promoted.

## Release decision

**PARTIALLY COMPLETE / HOLD.** Do not use this branch as production approval and do not merge until the release gate is independently satisfied.
