# Phase 1 progress — V67 source and PIT xG hardening

**Date:** 2026-12-13  
**Status:** HOLD — implementation hardening and source-rights review advanced; live provider ingestion remains unverified.

## Official StrikerAPI documentation checked

- `get_events`: 10 credits per call; supports shot events, `limit`, `offset` and `next_offset`. Its response exposes `events[].team_id`, `events[].shot.xg` and `events[].shot.xg_point_in_time`.
- `get_events` documentation defines `xg_point_in_time` as an xG model fitted only on earlier league seasons, avoiding the season's own goals and later seasons. It is null in the league's first seasons with located shots.
- `list_games`: 2 credits per call; supports exact `team`, `stage=league`, `status=final`, `limit`, `offset`, and returns `game_id`, `starts_at`, home/away team IDs and names.
- Events and box scores refresh daily around 10:00 UTC. The provider refetches matches for about 1.5 days after full time and replaces the current record.
- No per-record revision history is retained. A current record is not proof of what the provider served at an earlier historical date.
- The provider's usage-rights page permits storage, derived values, research, backtesting and training own models while the account is open. It prohibits redistributing the provider's data as a dataset, feed, file or API, and prohibits raw/bulk odds exports. The public repository must therefore not contain provider raw data or bulk match-level xG exports.

Official references:
- https://strikerapi.com/docs/get-events
- https://strikerapi.com/docs/list-games
- https://strikerapi.com/docs/timing-and-rights
- https://strikerapi.com/docs/usage-rights

## Code changes committed

### 1. Team-scoped historical schedule crosswalk

`strikerapi_pit_game_crosswalk.py` now queries `list_games` once per distinct target club using the provider's `team` filter, instead of downloading only the newest 200 league-wide matches.

- Exact normalized club names only; no fuzzy aliases.
- `stage=league` and `status=final` applied at source.
- Home target history is selected only from that club's home matches; away target history only from that club's away matches.
- Matches on the target UTC calendar date and later are excluded.
- Requires exact game and both team IDs before emitting a row.
- Budget is charged at 2 credits for every successful HTTP response, including malformed JSON schemas, so schema errors cannot accidentally create an overrun.
- The output reports unique clubs, successful schedule queries, actual estimated credits, insufficient history and budget omissions.

For one target fixture in each of five leagues, ten distinct clubs require 20 schedule credits. Up to four venue matches per club can then require up to 400 shot-event credits: 420 total, within a 500-credit monthly allowance if no other usage has consumed it.

### 2. PIT shot-data integrity

`strikerapi_pit_xg_collector.py` now:
- Rejects a response with a non-null `next_offset` instead of silently treating a partial first page as complete.
- Treats an empty shot-event response as missing xG for both teams, not 0.0.
- Continues to use only `xg_point_in_time`; ordinary/revalued `xg` is never substituted.
- Counts a successful HTTP response against the credit ceiling before validating its payload schema.

This deliberately fails closed. Pagination is not yet collected; if the API returns a paginated shot response, that match is excluded until a budget-aware page collector is implemented.

### 3. Regression tests

New tests cover:
- team-scoped schedule calls and per-club credit calculation;
- exact matching and same-day/future exclusion;
- successful but malformed response credit accounting;
- empty shot feeds not becoming zero xG;
- paginated/incomplete shot responses being rejected;
- successful malformed event response consuming credits before another match is attempted.

## Verification

GitHub Actions:
- https://github.com/ufukblt/Futbol/actions

A successful CI run verifies mocked regression behaviour only. It does not establish live StrikerAPI coverage or predictive performance.

## Remaining Phase 1 gates

1. A real StrikerAPI key is still not configured in GitHub Actions; no live five-league response has been validated.
2. The canonical workbook and V64 draft workbook remain outside the public repository. They must stay private.
3. The private provider workflow currently deletes its temporary response files after writing a sanitized run summary. Durable private storage and model ingestion are not yet connected.
4. PIT collector pagination is fail-closed, not yet implemented.
5. The historical prospective cohort still needs immutable pre-kickoff locks and at least 100 eligible matches before performance claims.
6. OpenPlay remains a historical challenger only (through 2025/26); upstream provenance/rights should be independently confirmed before ingestion.

**Decision:** Continue Phase 1. Do not promote StrikerAPI to production or label Phase 1 complete until live credentials, a private storage path, five-league coverage measurements and prospective lock/audit evidence are available.
