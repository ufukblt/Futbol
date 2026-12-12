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
