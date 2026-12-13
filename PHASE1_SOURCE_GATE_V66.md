# Phase 1 — xG source gate and provider decision (V66)

**Decision date:** 2026-12-13  
**Status:** HOLD — integration code and mocked QA exist, but no live credentialed five-league PIT run or production-grade fresh data history has been verified.

## Acceptance requirements

A production xG source must satisfy all of the following before ingestion:
1. Explicit coverage of Premier League, La Liga, Serie A, Bundesliga and Ligue 1.
2. Match-level home/away xG or shot-level xG that can be summed by team and match.
3. A verifiable observation/retrieval timestamp and a documented point-in-time method that avoids future-season leakage.
4. Rights that permit internal research, model training and derived forecasts for the intended personal use.
5. Stable fixture identifiers or a deterministic, audited match reconciliation.
6. Missing/partial shot coverage is represented as missing; current xG must never be substituted for point-in-time xG.
7. Raw provider data must not be published from this public repository unless the licence expressly permits redistribution.

## Provider assessment

| Provider | Useful capability | Limitation / rights | Decision |
|---|---|---|---|
| XGMind public archive | Open historical match xG; daily mirror sync | Open distribution has a 30-day lag; unsuitable as fresh pre-match xG | Historical challenger only |
| StrikerAPI | Five major leagues; shot-level events; `xg_point_in_time`; daily refresh; 500 free credits/month | `get_events` costs 10 credits per match, so the free allowance supports at most 50 match pulls before fixture/status calls. No per-record revision history. Requires API key. Raw data/feed redistribution prohibited; derived model outputs are allowed under its terms | Best current PIT candidate; collector is implemented, live pilot still blocked |
| OpenPlay v0.1.0 | 26,536 matches with event data; 669,404 shots with xG; five-league coverage 2014/15–2025/26; release states CC BY 4.0 | Snapshot only; no 2026/27 season. Upstream event-page provenance is not independently clarified | Historical challenger only pending provenance/rights review |
| PitchAPI | Advertises 77 competitions, shot-level xG, free 15,000 requests/day | Its own product page says it is not a licensed feed for betting integration | Excluded from this model's production path |
| Open-Matchday | Free fixtures/results/goals CSVs across the five leagues | Informational/non-commercial and attribution conditions; no xG | Fixture/result support only |

## Quantitative implications

- StrikerAPI free tier: 500 credits/month.
- One shot-event pull: 10 credits/match.
- Absolute ceiling: 50 matches/month if every credit is spent on events; practical ceiling is lower after fixture and status calls.
- Existing exact game crosswalk costs 2 credits per league. A five-league, four-venue-match-per-target pilot can require up to 410 credits (10 credits for five league lookups plus up to 400 for 40 shot-event pulls), within one monthly free allowance if no other calls consume credits.
- This is a targeted historical venue sample, not a complete five-league current-match feed.
- OpenPlay is a substantial independent historical benchmark, but cannot fill the current 2026/27 xG gap.

## Existing repository implementation

The PIT route was already implemented before this V66 source review; V66 reuses it rather than creating a duplicate:
- `strikerapi_pit_game_crosswalk.py`: exact normalized club-name crosswalk; queries `list_games` with league-stage and final-status filters; no fuzzy ID guessing.
- `strikerapi_pit_xg_collector.py`: reads only `shot.xg_point_in_time`, sums by exact home/away team IDs, preserves null PIT shots, rejects non-league rows and duplicate game IDs, and writes sanitized match/team input files with observation times and SHA-256 response hashes. Raw API payloads are not persisted.
- `test_strikerapi_pit_game_crosswalk.py` and `test_strikerapi_pit_xg_collector.py`: mocked tests cover exact matching, time leakage, PIT-only aggregation, null handling, venue-specific team inputs and credit ceilings.
- `offline_model_engine.py`: accepts the provider team-strength input as a separate input path.
- `SOURCE_CONNECTION_RUNBOOK.md`: documents private execution and storage boundaries.

The existing weekly `strikerapi_weekly_probe.py` uses `get_team_stats`, whose documented scope can include league and cup matches. Its output is explicitly labelled `league_and_cup_unfiltered`; it must not be substituted for the league-only PIT route.

## Data handling and model policy

- Keep Form, xG and Harman as separate tracks.
- Use StrikerAPI's `xg_point_in_time` only for eligible shot-level backtests; never silently fall back to ordinary `xg`.
- Retain provider, endpoint, league, game ID, retrieval timestamp, source freshness, shot count, PIT completeness, model version (when exposed), source response hash and fixture reconciliation evidence.
- Do not publish raw StrikerAPI payloads or a bulk match-level provider dataset in this public repository.
- A provider's daily refresh cadence is not evidence that every individual match record has a revision history.
- Stale XGMind records remain a separate delayed-data cohort and cannot be labelled fresh.
- No provider is promoted until a real five-league coverage audit, rights check and prospective lock test pass.

## Phase 1 exit criteria

1. Rights and provenance documented for every production source.
2. Five-league current-season source coverage measured from actual responses, not marketing claims.
3. PIT xG availability measured per shot and per match; nulls remain null.
4. Exact fixture reconciliation to an independent scoreboard.
5. Immutable pre-kickoff locks and post-match audits running.
6. At least 100 eligible prospective matches across multiple untouched time windows before any performance claim or model promotion.
7. Independent scorecard reports NLL, Top-1, Top-3, 1X2 log loss, Brier, goal MAE, league/freshness cohorts and date-cluster uncertainty.

## Current blockers

- No StrikerAPI API key is configured in the workflow environment, so no live response has been validated. API credentials must be added by the account owner as a GitHub Actions secret or used in a private environment; they must never be pasted into chat or committed.
- The V64 draft workbook and canonical model workbook are not installed in the repository's `data/` folder. They must not be copied into the public repository without an explicit privacy review.
- The historical OpenPlay snapshot does not include 2026/27 and its upstream data provenance requires confirmation before production use.
- The repository has mocked collector tests, but mocked tests are not evidence of live provider availability, actual coverage or prospective predictive accuracy.

**Conclusion:** V66 clarifies the source decision and confirms the existing PIT integration path. It does not declare Phase 1 complete. The next verification is a real, credit-capped five-league PIT sample through the existing collector, followed by private source retention and prospective locking. No stale or unlicensed source is silently substituted.
