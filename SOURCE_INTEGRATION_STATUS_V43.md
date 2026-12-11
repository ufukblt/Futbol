# V43 — Source integration status (hakem kapsam dışı)

Updated: 2026-12-12

This is an implementation ledger, not a claim that external feeds are already connected. A source is only marked INTEGRATED after an authenticated pull, raw response retention, schema validation, league coverage check, match-key reconciliation, freshness checks, and repeatable tests.

## Scope priority
1. Fixture identity and kickoff UTC
2. Match/team statistics and shot-level xG
3. Probable lineups and player availability
4. Injuries and suspensions
5. Opening/closing odds and timestamped movement
6. Immutable pre-match source snapshots and forecast locks

Referee appointments and referee/card propensity are explicitly OUT OF SCOPE.

## Repository baseline inspected
- `README.md`: Open-Matchday daily snapshots plus ESPN fixture/status mirror; current README explicitly says xG, confirmed lineups, injuries/suspensions and odds are not collected.
- `README_OFFLINE_MODEL.md`: Form, xG and Harman50 are separate; historical 385-match parity is retrospective only; canonical workbook remains an external input and is never overwritten.
- `FORECAST_LOCKING.md` and `forecast_lock_schema.json`: append-only pre-match locks, separate post-match audits, nulls preserved.
- Existing fixture reconciliation uses league-scoped explicit aliases, no fuzzy matching. Prior report says 88/88 fixture pairs matched on 2026-12-09; this does not establish current freshness or other data-field coverage.

## Source decisions

### PitchAPI — primary candidate for match, shot, xG, lineup and player-stat collection
Official docs: https://pitchapi.dev/docs
OpenAPI: https://pitchapi.dev/openapi.json
Base URL: https://api.pitchapi.dev/v1
Authentication: X-API-KEY header; key must be stored as GitHub Actions secret PITCHAPI_API_KEY, never committed.
Documented endpoints include:
- GET /v1/date/{date}?status=upcoming|played|all
- GET /v1/matches/{id}
- GET /v1/matches/{id}/shots
- GET /v1/matches/{id}/lineups
- GET /v1/matches/{id}/events
- GET /v1/matches/{id}/stats
- GET /v1/matches/{id}/players
- GET /v1/matches/{id}/advanced
Docs state free plan: current and previous season, 15,000 requests/day, 600/minute; no older archive, live push or bulk export. A pre-kickoff lineup may be predicted; persist the provider's confirmed flag and lineup_type and never relabel prediction as confirmed. Null remains null. This provider states it is not a licensed feed for broadcast or betting integration; use only within its terms for internal research and model development.
Status: DOCUMENTED; NOT YET AUTHENTICATED OR INGESTED.

### StrikerAPI — odds and independent lineup/availability/statistics challenger
Docs: https://strikerapi.com/docs
Timing/rights: https://strikerapi.com/docs/timing-and-rights
Documented free allowance: 500 credits/month; endpoint costs vary. Odds endpoint refreshes hourly for matches in the next four days. Historical opening/closing definitions are provider-specific; some historical final prices have null capture timestamps. xg_point_in_time is recommended for historical model tests; ordinary xg is refitted and can be revised. Provider states it does not retain per-record revision history.
Use a low-credit sampling budget first. Archive every response locally with retrieval UTC, endpoint, request parameters and SHA-256. Do not use ordinary xg as a historical pre-match feature.
Status: DOCUMENTED; NOT YET AUTHENTICATED OR INGESTED.

### Injury Wire — injury/suspension cross-check
https://injurywire.com/data/
Provider states coverage of all five major leagues in 2026/27; records include player, club, position, injury/body area, dates, absences and source links; update frequency differs by league. Custom data exports/licensing are by enquiry. Public page visibility does not establish bulk API permission.
Status: PUBLIC RESEARCH SOURCE; AUTOMATED INGEST/REDISTRIBUTION RIGHTS NOT VERIFIED. Until permission is clear, manually record source URL, published/retrieved time, player, status and evidence.

### LeagueSpy / Starting11 — probable lineup cross-check
https://leaguespy.com/
https://dugout.starting11.com/predicted-lineups/
Use as independent manual corroboration only until automated access, terms and stable identifiers are verified. Absence from a list means UNKNOWN, not fit.
Status: CANDIDATES; NOT INGESTED.

### Open-Matchday + ESPN — fixture/statistics baseline
Open-Matchday: https://github.com/oladeeayo/open-matchday
ESPN scoreboard/summary collectors already exist in this repository.
Open-Matchday fields and coverage vary; blank is unavailable, never zero. Its stated terms are informational/non-commercial with attribution and upstream provider rights still apply. Do not use as a commercial data feed.
Status: EXISTING COLLECTORS; latest successful scheduled run must be verified before treating as live.

## Required normalized records
Every record must include: source, source_record_id (if supplied), league, home/away team IDs and raw names, kickoff_utc, retrieved_at_utc, source_updated_at (nullable), raw_payload_sha256, schema_version, license/use_class, status, and quality flags.
Match keys must be reconciled using exact IDs or reviewed league-scoped aliases. No fuzzy auto-matching.
Never infer zero from missing values; never infer player fitness from absence; never infer confirmed XI from a predicted lineup.

## Integration gates
A source cannot be promoted until:
1. Authenticated sample responses are captured for each of the five leagues.
2. Raw payloads are stored immutably with SHA-256 and UTC retrieval time.
3. Schema and field-level null coverage reports pass.
4. Team/player/match IDs reconcile without unreviewed fuzzy matches.
5. Freshness and pre-kickoff cutoff are tested.
6. Provider terms permit the intended internal research/model use.
7. Unit and integration tests pass on representative matches.
8. Data is kept separate from the canonical 529-match workbook until audited.

## Next execution steps
1. Add PitchAPI collector and mocked tests; wait for PITCHAPI_API_KEY secret before live validation.
2. Add StrikerAPI low-credit sampler and budget guard; wait for STRIKERAPI_API_KEY secret before live validation.
3. Add injury/lineup evidence ingestion in manual-first mode; no scraping before rights check.
4. Extend data-quality report to show coverage by league, match, field, source and age.
5. Add source snapshot IDs to draft forecasts; enable lock only when cutoff and freshness gates pass.
6. Run first 50-match pilot and compare missingness, disagreement and score-model NLL/Brier/exact-score metrics.

## Current status
- PitchAPI: documented, not integrated.
- StrikerAPI: documented, not integrated.
- Injury Wire: manual source identified; automated rights not cleared.
- LeagueSpy/Starting11: manual candidates; automation not cleared.
- Open-Matchday/ESPN: collectors exist; live scheduled health must be verified.
- Forecast locks: local append-only mechanism exists; prospective records remain a separate acceptance gate.
- Overall model status: HOLD / research-validation.
