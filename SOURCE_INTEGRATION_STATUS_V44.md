# V44 — Integration progress and remaining gates
Updated: 2026-12-12

## Scope
Five major European leagues only. Referee data is excluded by user decision.
Priority: match identity/fixtures, xG and match statistics, probable lineups, injuries/suspensions, odds and movement, provenance/freshness, immutable pre-match forecast locks.

## Work committed to ufukblt/Futbol
- `pitchapi_collector.py`: raw daily match collector, match detail, shots, lineups, stats, events, player stats and advanced analytics. Only drills into matches whose league is explicitly identified as one of the five major leagues; unclassified/out-of-scope fixtures are skipped. Raw responses receive SHA-256 and UTC retrieval timestamps. 429 halts collection.
- `test_pitchapi_collector.py`: mocked API tests, league filter, null/404 semantics.
- `strikerapi_collector.py`: date-wide odds snapshot mode (10 credits) and CSV-driven per-match sampler with strict credit ceiling for odds (5), lineups (5), movement (10), availability (5).
- `test_strikerapi_collector.py`: budget ceiling, date-wide odds, raw hash and availability input tests.
- `audit_source_snapshots.py`: verifies raw payload hashes, missing files, observed nulls and age.
- `test_audit_source_snapshots.py`: hash/null/missing file tests.
- `validate_availability_evidence.py`: validates manual injury/availability records with required source URL and timezone-aware observation time.
- `test_validate_availability_evidence.py`: evidence validation tests.
- `.github/workflows/test_pitchapi_collector.yml`: CI workflow includes the source collector and audit tests.
- `README.md`: updated operational instructions.

## Source semantics and constraints
### PitchAPI
Official docs:
- https://pitchapi.dev/docs
- https://pitchapi.dev/docs/schedule
- https://pitchapi.dev/docs/shots
- https://pitchapi.dev/docs/lineups
Free tier: 15,000 requests/day; current and previous season; all endpoints and listed leagues according to provider. Shot-level xG is returned in metres-normalised coordinates; xGOT can be omitted. Predicted lineups may be available up to ~48h pre-match; `confirmed=false` and `lineup_type` must remain predicted. 404 ANALYTICS_UNAVAILABLE is not a missing match. The provider says this is not a licensed broadcast/betting feed. Internal research use and data retention/redistribution terms still need a rights check before any public sharing.
Status: collector code exists; no API secret configured in this session; no live ingestion verified.

### StrikerAPI
Official docs:
- https://strikerapi.com/docs/get-odds
- https://strikerapi.com/docs/get-lineups
- https://strikerapi.com/docs/get-line-movement
- https://strikerapi.com/docs/get-availability
Free allowance: 500 credits/month. get_odds: 5 credits per match or 10 per date; refreshes hourly for games in the next four days. get_line_movement: 10 credits per match; hourly snapshots. get_lineups and get_availability: 5 credits each, provider says daily refresh around 10:00 UTC.
Critical: get_availability is NOT an injury feed. Provider explicitly says absence means a player missed two or more recent matchday squads and may be injured, suspended, ill or dropped. It also reports likely_suspended after red card; yellow-card bans are not modelled. Never map absent to injured or available.
Lineups endpoint describes starting XIs/bench/substitutions; not documented as pre-match predicted XI. Use it as historical/confirmed audit only, not probable XI feature.
Odds source fields include opening/closing and captured_at, but some historical final lines have null captured_at. Null capture time is not point-in-time evidence and must not enter a cutoff-based pre-match feature.
Status: collector code exists; no API secret configured and no live ingestion verified.

### Injury Wire / LeagueSpy / Starting11
- Injury Wire: https://injurywire.com/data/
- LeagueSpy: https://leaguespy.com/
- Starting11: https://dugout.starting11.com/predicted-lineups/
Public pages identified, but automated access, stable endpoint, bulk rights and retention terms are not verified. Manual evidence intake is prepared. Do not scrape until terms are cleared. Missing player entry means unknown, not available.

### Existing fixture/statistics layer
Open-Matchday and ESPN collectors remain in repository. Open-Matchday terms say informational/non-commercial use with attribution and upstream provider rights may apply. Keep separate from commercial use. ESPN summaries do not establish official lineups unless a specific response field confirms them.
Existing fixture reconciliation uses explicit league-scoped aliases and no fuzzy matching.

## Public repository storage decision
The GitHub repository is public. Raw third-party payloads are NOT automatically committed or uploaded as workflow artifacts because that could expose licensed/contracted source data. The scheduled PitchAPI raw-data workflow was removed for this reason. Collector scripts and tests can remain public; live raw-data persistence needs a private storage destination and source terms check. No secrets or provider keys are committed.

## Test/CI status
- GitHub Actions run #11, commit 5e48f257ae54e3b98d488bae25b89577dc68ae51, completed SUCCESS on 2026-12-11 23:08 UTC.
- Job `unit-tests`: setup, checkout, Python setup and mocked collector/audit tests all completed successfully.
- This verifies mocked tests only. It does NOT verify live provider authentication, five-league API coverage, data rights, or live schema stability.

## Remaining gates
1. Configure PITCHAPI_API_KEY as a GitHub Actions secret and provide a private data destination before live raw retention.
2. Capture representative PitchAPI responses across all five leagues; confirm league field schema, IDs, fixture coverage, xG and lineup freshness.
3. Run the test workflow and fix any failures based on actual logs.
4. Configure STRIKERAPI_API_KEY securely; run date-wide odds sample within 10-credit daily budget and verify league coverage and captured_at semantics.
5. Use StrikerAPI get_line_movement only on selected games under a 500-credit/month cap.
6. Resolve source-ID crosswalks between PitchAPI and StrikerAPI; never join on team-name fuzzy matching.
7. Establish lawful/manual injury evidence from club statements and Injury Wire, with timestamped source links.
8. Collect LeagueSpy/Starting11 probable XI evidence manually until automation rights are clear; persist status/probability as source-provided or null.
9. Build a common match-source snapshot manifest and field coverage report by league, match, source and age.
10. Only then connect validated features to the separate Form, xG and Harman models; keep nulls and source disagreements visible.
11. Generate prospective immutable pre-match locks only after source cutoff, workbook availability, and quality gates pass.
12. Run a minimum 50-match prospective pilot before any model promotion.

## Current honest status
- Code scaffolding: committed; mocked CI tests PASS.
- Live PitchAPI: NOT VERIFIED.
- Live StrikerAPI: NOT VERIFIED.
- Injury feed: manual evidence path prepared; automation not cleared.
- Probable lineup feed: source candidates only; no live integration verified.
- Odds feed: collector prepared; no live integration verified.
- Model: HOLD / research-validation.
