# Source connection runbook — V48

This document separates repository-ready integration from credentials and provider permissions that only the account owner can supply.

## Current verified keyless layer
The scheduled public workflow collects Open-Matchday and ESPN snapshots, reconciles fixture identities, normalizes observations, and writes a field-level coverage/freshness report. It does not provide xG, probable lineups, injuries, bookmaker odds, or odds movement.

## Provider accounts and credentials
Never paste keys into chat, source files, CSVs, issue comments, or commits. Add them only in GitHub:
1. Open repository Settings → Secrets and variables → Actions.
2. Create repository secrets named `PITCHAPI_API_KEY` and `STRIKERAPI_API_KEY`.
3. Do not grant secrets to forked pull requests.
4. Rotate a key immediately if it is exposed.

The collectors are:
- `pitchapi_collector.py`: date/match payloads, shot-level xG, lineups, stats, events and player data. Provider responses distinguish predicted from confirmed lineups; preserve that distinction.
- `strikerapi_schedule_crosswalk.py`: schedule IDs matched only by exact league/date/home/away keys.
- `strikerapi_collector.py`: odds, lineups, movement and recent squad availability under an explicit credit ceiling.

## Storage and licensing gate
The repository is public. Do not commit raw PitchAPI or StrikerAPI responses, upload them as public Actions artifacts, or publish derived player/bookmaker-level records until the provider's current terms explicitly permit the intended storage, retention and redistribution. A successful API call alone is not permission to publish its response.

Until that gate is cleared, run provider collectors only in a private/local environment with secrets injected through environment variables, keep raw responses outside this public repository, and retain only a compliance-approved normalized output. The current public daily workflow intentionally does not call these providers.

## PitchAPI collection
The provider documents the date response as `data.matches`, a success envelope under `data`, and errors under `error`. Use UTC dates and specify the required match status. The collector preserves raw response hashes and provider error codes. Before relying on a run, verify the returned match count, target league labels, match IDs, and endpoint availability; a 404 `ANALYTICS_UNAVAILABLE` is not a missing match.

Example local command:
```bash
export PITCHAPI_API_KEY='(set privately in your shell)'
python pitchapi_collector.py --from YYYY-MM-DD --to YYYY-MM-DD --out /private/path/pitchapi_snapshots
```

## StrikerAPI collection
The free allowance documented by the provider is 500 credits/month. A date-wide odds request costs 10 credits; match odds/lineups/availability calls cost 5 credits each; line movement costs 10. Keep a strict budget. One odds snapshot is not opening odds or a movement series. Availability is recent matchday-squad presence, not a medical injury report.

Before running the sampler, build an exact-only schedule crosswalk and inspect all statuses. Do not pass ambiguous or unmatched game IDs to the collector. Keep PitchAPI and StrikerAPI IDs in separate columns.

## Manual evidence intake
Use `availability_evidence.py` with a JSONL file containing one JSON object per line. Required fields are `league`, `team`, `subject`, `evidence_type`, `status`, `source_type`, `source_url`, `published_at_utc`, `captured_at_utc`, and `valid_for_kickoff_utc`. Optional `notes` records the relevant quotation/context without copying long articles.

Example record (replace with a real, verified source; this is a schema example, not a real injury report):
```json
{"league":"Premier League","team":"Arsenal","subject":"Player name","evidence_type":"injury","status":"confirmed_out","source_type":"official_club","source_url":"https://club.example/news","published_at_utc":"2026-12-12T10:00:00Z","captured_at_utc":"2026-12-12T10:05:00Z","valid_for_kickoff_utc":"2026-12-13T15:00:00Z","notes":"Official statement"}
```

Validate:
```bash
python availability_evidence.py /private/path/availability.jsonl --out /private/path/validated.json
```
An empty input means zero observations, not 100% coverage. A squad absence is not an injury diagnosis. Missing means unknown, not available. `predicted_starter` and `confirmed_starter` are distinct; do not promote a prediction to confirmed. This validator is an evidence quality gate only and does not yet feed the forecasting model.

## Model promotion gates
No source is model-ready solely because it exists. Before using a new field:
1. Verify fixture identity and event ID by exact crosswalk.
2. Record source URL, retrieved/published timestamp, timezone, raw snapshot hash and evidence status.
3. Measure missingness and freshness by league and field.
4. Keep predicted and confirmed lineups separate.
5. Preserve missing xG/odds/availability as missing.
6. Compare the incremental effect against Form, xG and Harman separately on identical chronological holdout windows.
7. Keep all prospective locks immutable and audit results in a separate layer.

## Unresolved external prerequisites
- Account-owner API keys are not present in this repository.
- Provider storage/redistribution rights have not been approved for public-repository retention.
- No manually sourced lineup/injury evidence has been supplied.
- Therefore live provider coverage and model promotion remain unverified/HOLD. These are not software defects that can be truthfully marked complete without credentials, provider responses and rights approval.

## Venue-aware xG and historical timing
The StrikerAPI weekly coverage probe requests `get_team_stats` with `venue=home` for the home team and `venue=away` for the away team, with `last=5`. This is a venue-specific recent-match sample, not a pure league-only sample; the provider documents per-match aggregates over final matches in the competition feed, including league and cup stages where present. Keep the competition scope visible. The provider also states that standard xG can be revalued when its location model is refitted; do not use current `xg_for/xg_against` values as historical point-in-time backtest inputs. Only a documented point-in-time field may be considered for chronological backtests.

## League-only point-in-time xG route (V60)

The weekly `get_team_stats` aggregate is deliberately not accepted by the model while its league/cup scope is unproven. A separate collector now uses the provider's match-level `get_events(kind=shots)` response and reads only `shot.xg_point_in_time`.

Prepare a CSV from exact `list_games` results with `stage=league`; include:
`game_id,league,stage,kickoff_utc,home_team,away_team,home_team_id,away_team_id`.
Do not fuzzy-match IDs. The collector rejects non-league stages, unsupported leagues, duplicate IDs, missing team IDs and timezone-naive kickoffs.

Run in a private environment:
```bash
export STRIKERAPI_API_KEY='(set privately in your shell)'
python strikerapi_pit_xg_collector.py --games /private/path/league_games.csv --out /private/path/pit_xg --max-credits 120
```

Each match costs 10 credits; the hard run cap is 125 credits. The free account allowance is 500 credits/month, so this is a selective sample rather than full five-league all-match coverage. The collector does not write raw API payloads; it emits `summary.json` and `model_inputs.json` with per-match PIT xG, exact team IDs, venue-specific last-five team aggregates (minimum three games), observation timestamps and SHA-256 source hashes. Only matches with complete PIT xG for both sides contribute to team aggregates. Current/revalued `xg` is not substituted for `xg_point_in_time`.

The output model input uses `competition_scope=league_only` and can be supplied to `offline_model_engine.py --provider-team-strength`, alongside a fixture CSV with timezone-aware `input_cutoff_utc` and `kickoff_utc`. Provider snapshot time must be at or before the forecast cutoff. This route is implemented and mocked-testable; it is not live-verified until the account secret is configured and a real provider run returns valid rows.

### Automatic exact game-ID preparation for the PIT collector

For a small target slate, `strikerapi_pit_game_crosswalk.py` now performs one `list_games(stage=league,status=final)` query per unique target club using the provider's `team` filter (2 credits each), then selects only that club's requested venue matches. This avoids truncating the league-wide schedule to its newest 200 matches. It writes `pit_games.csv` with provider game IDs and team IDs for the PIT xG collector.

Target CSV schema: `date,league,home_team,away_team`.

```bash
export STRIKERAPI_API_KEY='(set privately in your shell)'
python strikerapi_pit_game_crosswalk.py --targets /private/path/target_fixtures.csv --out /private/path/pit_crosswalk --last 4 --max-credits 20
python strikerapi_pit_xg_collector.py --games /private/path/pit_crosswalk/pit_games.csv --out /private/path/pit_xg --max-credits 120
```

One target fixture in each of the five leagues normally selects up to 40 unique history matches (four home matches for each home team plus four away matches for each away team): 20 credits for ten team-schedule queries and up to 400 credits for shot events. This fits within the documented 500-credit monthly free allowance, before any odds or lineup calls. Actual selected count may be lower due to shared matches, missing history, exact-name mismatches or provider coverage. The crosswalk does not fuzzy-match team names; it queries each distinct club once, reports unmatched/insufficient venue histories and budget omissions, and never guesses IDs. For larger slates, increase the crosswalk budget deliberately while staying inside the monthly provider allowance. A league-specific alias should be added only after independently verifying the club identity.

## Point-in-time league-only xG path (V60/V61)

For a research-grade xG input, do not use the legacy season aggregate endpoint as if it were league-only: its documented aggregation may include cup stages. The separate PIT path uses:

1. `strikerapi_pit_game_crosswalk.py` to call `list_games` with `stage=league` and `status=final`, exact normalized team-name matches, exact provider team IDs and only matches strictly earlier than the target fixture's UTC calendar date.
2. `strikerapi_pit_xg_collector.py` to call `get_events(kind=shots)` and sum `shot.xg_point_in_time` only. It ignores current/revalued `shot.xg`, preserves null when PIT xG is incomplete, and builds home/away venue-specific aggregates from up to five completed league matches (minimum three).

Private local sequence:
```bash
python strikerapi_pit_game_crosswalk.py --targets /private/fixtures.csv --out /private/pit_crosswalk --last 4 --max-credits 10
python strikerapi_pit_xg_collector.py --games /private/pit_crosswalk/pit_games.csv --out /private/pit_xg --max-credits 120
python offline_model_engine.py --workbook /private/canonical.xlsx --fixtures /private/fixtures.csv --provider-team-strength /private/pit_xg/model_inputs.json
```

The free StrikerAPI allowance is limited (documented as 500 credits/month); five league list calls consume 10 credits, and each shot-event match call consumes 10 credits. Actual costs and provider terms must be checked before each operational use. Never paste the key into chat or commit it. Never upload raw responses or derived per-team values to this public repository.

The model's `--max-history-age-days` defaults to 14. A team without a strictly-prior match inside that window makes the fixture `STALE_TEAM_HISTORY`, not READY. This is a data-quality block, not a prediction failure. No forecast should be locked while team history is stale or required source fields are unverified.


## Private five-league PIT xG probe (V68)

The manual workflow [Private StrikerAPI PIT xG source probe](.github/workflows/private-strikerapi-pit-probe.yml) now performs the following sequence after `STRIKERAPI_API_KEY` is configured as a GitHub Actions secret:

1. Calls `get_data_status` for each of the five target leagues (1 credit each) and requires the `events` dataset to be reported fresh.
2. Reads `X-Credits-Remaining` from provider response headers. If the header is absent, the workflow holds rather than assuming the account still has its free allowance.
3. Calculates a safe, dynamic history sample from the actual remaining balance. It reserves up to 20 credits for ten distinct club schedule queries and up to 400 credits for 40 shot-event matches (four home/away venue matches per target club).
4. Collects the keyless Open-Matchday/ESPN fixture snapshots, reconciles fixtures, and selects one upcoming ESPN-matched fixture per league.
5. Queries exact team-filtered league schedules, then collects only league-stage PIT shot xG. The shot collector stops at the per-run budget and the provider's live credit balance.
6. Publishes only aggregate coverage counts by league. It does not publish team names, match IDs, match-level xG values or raw provider payloads. All temporary provider responses and derived inputs are deleted at job end.

At a fresh 500-credit monthly balance, the maximum planned sample is 425 credits: 5 freshness checks + 20 team-schedule lookups + 400 shot-event calls. If the remaining balance is lower, the probe reduces the number of venue matches per target club; if fewer than 120 credits remain after freshness checks, it does not start the collection. This is a source-coverage probe only, not production ingestion or model promotion.

The workflow is registered and active but must be manually dispatched after the account owner adds the secret. No API key should be pasted into chat, a source file, an issue or a commit.

### Immutable PitchAPI snapshot storage (2026-12-13)
- `pitchapi_match_xg` is the preserved first-import compatibility table. Do not update or delete its existing rows.
- New ingestion writes each run to `pitchapi_match_xg_snapshots`, keyed by provider, provider match ID and ingestion-run ID. This keeps each run's observed timestamp and both payload hashes.
- The snapshot table has RLS enabled, no anon/authenticated privileges or policies, service-role SELECT/INSERT only, and a database trigger that rejects UPDATE/DELETE.
- `pitchapi_team_venue_strength_ready` now derives features from the latest immutable snapshot per provider match. The ingestion Edge Function `pitchapi-github-ingest` version 7 writes to the snapshot table.
- The initial 394 verified rows were copied from the preserved first import without changing the legacy table. The next scheduled run must verify that a second ingestion run appends a second snapshot and that the feature view remains populated. Do not manually update old snapshot rows.
