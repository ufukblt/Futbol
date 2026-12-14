# PHASE 1 — V86: First successful pre-match lineup ingestion and collector recovery
Date: 2026-12-14
Status: HOLD — Phase 2 remains blocked.

## Code changes
Commit `ab9dbbe6fa04d4cfd68a621aa8cb941a3f24bb47`:
- `pitchapi_collector.py` now catches a fixture-date-index `PitchAPIError`.
- On HTTP 429 it writes a machine-readable manifest with the failing source key, UTC retrieval timestamp, error text, `stopped_on_rate_limit=true`, and `rate_limit_stage=fixture_date_index`.
- Non-429 fixture-index request errors are similarly preserved with a distinct stop state.
- It does not retry, bypass quota, or fabricate fixture rows.

Test commit `d9b914c32c1f54e849c07d96746a20a7499440f3`:
- Added `test_date_index_rate_limit_writes_failure_manifest`.
- Python regression test run 49234452082: SUCCESS.
- Source collector test run 49234452061: SUCCESS.
- Python regression run 49234435041: SUCCESS.
- Source collector run 49234435091: SUCCESS.

## First successful PitchAPI ingestion
GitHub Actions run 49234435049 completed SUCCESS on 2026-12-14 07:21 UTC.
- Snapshot window: 2026-12-14 through 2026-12-16 UTC.
- Raw manifest integrity: passed; no missing files, SHA-256 mismatches, byte-count mismatches, or invalid records.
- Normalizer: 4 lineups normalized, 0 rejected.
- Supabase ingestion run_id: 14.
- Submitted: 4; inserted: 4; duplicates ignored: 0.
- All four are `PREDICTED_BOTH`; home_confirmed=false and away_confirmed=false.
- All rows have 11 home starters and 11 away starters.
- All four have 64-character lineup and match SHA-256 values.
- Supabase now contains 4 lineup rows. Forecast locks remain 9.

League distribution:
- Premier League: 1
- La Liga: 1
- Serie A: 2
- Bundesliga: 0
- Ligue 1: 0

These are validly ingested predicted-XI snapshots, not confirmed official starting XIs. Do not label them confirmed and do not treat the 4 rows as five-league coverage.

## Fixture sanity check
The four match pairings and kickoff times (Atalanta-Genoa 17:30 UTC; Juventus-Monza 19:45 UTC; Espanyol-Celta Vigo 20:00 UTC; Hull City-Tottenham 20:00 UTC) were independently corroborated against fixture listings and official competition/club pages:
- Guardian fixtures: https://www.theguardian.com/football/fixtures/2026/Dec/14
- Serie A official match programme: https://images.legaseriea.it/image/private/fl_attachment/prd/uo7754ymdimyvtzkbdjl.pdf
- Atalanta official squad list (09 Dec 2026): https://en.atalanta.it/news/riga-v-atalanta-the-squad-list-2026-27-uecl-league-phase-md5
- Juventus official 2026/27 squad: https://www.juventus.com/en/teams/first-team-men/squad/
- Premier League Hull City 2026/27 squad: https://www.premierleague.com/en/clubs/88/hull-city/squad?se=777
- Espanyol 2026/27 squad: https://espanyolnews.com/squad

This confirms the fixture slate and several named squad members, but is NOT a full independent validation of every predicted XI selection or player-to-team mapping. All 4 remain provider-predicted snapshots.

## Phase 1 gate impact
Improved: the first real pre-match lineup payloads have been ingested and hashed.
Not closed:
- 4 snapshots are only from 3/5 leagues.
- 0 confirmed lineups in this ingestion.
- 100 genuine prospective forecast locks still required, at least 20 per league.
- Need repeat snapshots over time and validate the provider's predicted XI quality against official confirmed lineups.
- Need complete source rights/model-training clarification.
- Need chronological untouched evaluation windows and coverage checks.

No forecast locks were created or modified by this work. Phase 2 remains blocked.
