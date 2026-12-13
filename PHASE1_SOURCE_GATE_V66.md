# Phase 1 — xG source gate and provider decision (V66)

**Decision date:** 2026-12-13  
**Status:** HOLD — no source currently satisfies every Phase 1 requirement for complete, free, current, five-league, match-level point-in-time xG.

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
| StrikerAPI | Five major leagues; shot-level events; `xg_point_in_time`; daily refresh; 500 free credits/month | `get_events` costs 10 credits per match, so the free allowance supports at most 50 match pulls before status/fixture calls. No per-record revision history. Requires API key. Raw data/feed redistribution prohibited; derived model outputs are allowed under its terms | Best current PIT candidate; credential and coverage pilot required |
| OpenPlay v0.1.0 | 26,536 matches with event data; 669,404 shots with xG; five-league coverage 2014/15–2025/26; data release states CC BY 4.0 | Snapshot only; no 2026/27 season. The public directory notes the upstream event pages are WhoScored and that upstream rights are not independently clarified | Historical challenger only pending provenance/rights review |
| PitchAPI | Advertises 77 competitions, shot-level xG, free 15,000 requests/day | Its own product page says it is not a licensed feed for betting integration | Excluded from this model's production path |
| Open-Matchday | Free fixtures/results/goals CSVs across the five leagues | Its own collector notes restrict use to informational/non-commercial and requires attribution; it does not supply xG | Fixture/result support only |

## Quantitative implications

- StrikerAPI free tier: 500 credits/month.
- One shot-event pull: 10 credits/match.
- Absolute ceiling: 50 matches/month if every credit is spent on events; practical ceiling is lower after fixture and status calls.
- A complete five-league match feed therefore cannot be promised on the free tier. Any sampled pilot must publish its per-league coverage and missing-match rate.
- OpenPlay is a substantial independent historical benchmark, but cannot fill the current 2026/27 xG gap.

## Data handling and model policy

- Keep Form, xG and Harman as separate tracks.
- Use StrikerAPI's `xg_point_in_time` only for eligible shot-level backtests; never silently fall back to its ordinary `xg` field.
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

- No StrikerAPI API key is configured in the workflow environment, so no live response has been validated by this repository.
- The V64 draft workbook and canonical model workbook are not installed in the repository's `data/` folder. They must not be copied into the public repository without an explicit privacy review.
- The historical OpenPlay snapshot does not include 2026/27 and its upstream data provenance requires confirmation before production use.

**Conclusion:** V66 narrows the source decision but does not declare Phase 1 complete. The safe path is an OpenPlay historical benchmark (subject to provenance review), XGMind delayed archive as a separate comparator, and a credentialed StrikerAPI PIT pilot with strict credit and rights controls. No stale or unlicensed source is silently substituted.
