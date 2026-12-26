# Football-Data.org Free API — Phase 1 Read-only Probe (V178)

Date: 2026-12-27 (Europe/Istanbul)

## Purpose
Evaluate Football-Data.org as an independent, Form-only fixture/result source for the 2026/27 season across Premier League, La Liga, Bundesliga, Serie A and Ligue 1.

## Official documentation audit
- Free tier: 12 competitions, delayed scores/schedules, fixtures and league tables; 10 requests/minute.
- The official Free Tier coverage page lists all five target leagues.
- v4 supports competition match queries filtered by season; season filter uses the starting year.
- Free tier does not provide xG, shot-level data, injuries or confirmed lineups.
- Required visible attribution: `Football data provided by the Football-Data.org API`.
- Terms last updated 2018-06-01. API key is limited to a single application. The terms do not expressly clarify private ML training, long-term local snapshots, or betting-model use. Written clarification is required before ingestion, retention or model use.
- The API owner states it uses multiple upstreams and performs manual and automated data checks; upstream provenance/rights still need clarification for our intended use.

Official sources:
- https://www.football-data.org/pricing
- https://www.football-data.org/coverage
- https://docs.football-data.org/general/v4/index.html
- https://docs.football-data.org/general/v4/policies.html
- https://www.football-data.org/about

## Safe probe implementation
- Script: `scripts/football_data_org_free_probe.py`
- Workflow: `.github/workflows/football-data-org-free-probe.yml`
- Manual dispatch only; no recurring schedule.
- Five requests are made sequentially, spaced 6.5 seconds apart (under the 10 requests/minute free limit).
- The probe prints aggregate counts/statuses/date bounds only. It does not save raw provider payloads, create database rows, update model features, or create prediction locks.
- The API key is read only from the GitHub Actions secret `FOOTBALL_DATA_ORG_API_KEY`; never place it in code or chat.
- No live probe has run yet because no key has been connected.

## Activation
1. Register for the free API key: https://www.football-data.org/client/register
2. Verify the registration email and obtain the key from the provider.
3. In GitHub: `ufukblt/Futbol` → Settings → Secrets and variables → Actions → New repository secret.
4. Secret name: `FOOTBALL_DATA_ORG_API_KEY`; value: the provider key.
5. Run Actions → `Football-Data.org Free Read-only Probe` → Run workflow → season start year `2026`.

Do not paste the key into ChatGPT or commit it.

## Acceptance gates
- All five competition requests return HTTP 200.
- Each response contains a valid matches array and current 2026/27 season data.
- Match counts, status counts and kickoff-date bounds are reviewed per league.
- Any league missing or incomplete remains UNKNOWN/UNVERIFIED; no inferred coverage.
- Written permission is obtained for private model training, long-term storage/snapshots and betting-related derived forecasts before any ingestion or use.
- Only after these gates may a separate append-only Form source pipeline be designed. Keep it independent from Football Charts, OpenFootball, XGMind, 11footy, PitchAPI and all xG sources.

## Current status
`DOCUMENTATION_VERIFIED; FIVE_LEAGUE_FREE_COVERAGE_LISTED; API_KEY_NOT_CONNECTED; LIVE_PROBE_NOT_RUN; MODEL_USE_RIGHTS_PENDING`.

Phase 1 remains HOLD. This candidate is not yet approved for production or prediction locks.
