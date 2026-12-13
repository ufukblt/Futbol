# PHASE 1 progress — V77
Date: 2026-12-14 (Türkiye)

## Gate status
Phase 1 remains **HOLD**. No Phase 2 transition.

## 1. Real lineups
- PitchAPI lineup table: 0 rows.
- Previous successful-looking PitchAPI workflow was not a successful data ingest: collector saw 11 fixtures, skipped 78 out-of-scope fixtures, stopped on rate limit, normalized 0 lineups, rejected 10.
- ESPN independent lineup extraction is already scheduled four times daily through \`.github/workflows/daily-free-snapshot.yml\`.
- Latest verified ESPN extraction before this update: 0 confirmed XI observations. Rejection reasons: 5 events were no longer pre-kickoff; 4 were outside the 12-hour confirmation window. No roster-to-XI inference is allowed.
- ESPN extraction now verifies the raw summary file against the manifest SHA-256 and byte count before extracting any starting XI.
- The PitchAPI lineup workflow now prints rejection reason counts and sample rejected match IDs when no eligible lineups are available.
- Upcoming ESPN snapshots should be checked again inside the 12-hour confirmation window. Until a row is actually written and verified, lineup status remains UNKNOWN.

## 2. Shot-level xG
Current verified PitchAPI shot coverage:
- 1,786 distinct shot rows.
- 61 distinct matches across five leagues.
- Bundesliga: 11 matches / 363 shots.
- La Liga: 14 matches / 370 shots.
- Ligue 1: 11 matches / 317 shots.
- Premier League: 12 matches / 352 shots.
- Serie A: 13 matches / 384 shots.

This is recent 7-day coverage, not complete 60-day coverage. The separate 60-day pull yielded 400 match-level rows but no shot-level rows. Historical shot gap remains open. Provider quota must not be hammered with repeated broad pulls.

## 3. Raw payload SHA-256 integrity
- Added \`pitchapi_manifest_integrity.py\`: verifies every raw payload in a collector manifest against its SHA-256 and byte count, and fails closed on missing payloads, duplicate keys, invalid hashes, or mismatches.
- Added unit tests for valid payloads, hash mismatch, missing payload, and duplicate manifest keys.
- Both PitchAPI xG and PitchAPI lineup workflows now run this verifier before normalization.
- GitHub regression workflow now includes both the manifest-integrity tests and the previously omitted PitchAPI lineup-normalizer tests.
- The regression run for commit \`d8eaa1a8fc0990252c0541c7c7560e939d8429a3\` succeeded (run 49168199837).
- Historical raw payloads from prior runs were deleted after ingestion; their stored hash strings can be format-checked but cannot be re-computed without the original bytes. New collections will be re-hashed before normalization and ingestion.
- ESPN lineup extraction also now re-computes each summary snapshot SHA-256 before using its roster data.

## 4. Prospective forecast locks
Current Supabase count: 9 / 100.
- Bundesliga: 1 / 20
- La Liga: 2 / 20
- Ligue 1: 1 / 20
- Premier League: 2 / 20
- Serie A: 3 / 20

91 additional genuine prospective locks are required. At the latest check, 4 of the existing 9 had not yet reached kickoff; the rest are historical locks and must remain frozen. The current pipeline only locks eligible fixtures within 48 hours and with point-in-time data. Do not widen the window or fabricate locks to hit the target. Continue accumulating through scheduled runs and check each lock's kickoff/cutoff ordering, provenance, and immutability.

## Scheduled next checks (Türkiye time)
- PitchAPI xG: 06:15.
- PitchAPI lineups: 06:45.
- ESPN snapshots: four times daily; the next useful confirmed-XI check is when the event is inside the 12-hour pre-kickoff window.

## Current conclusion
Raw hash verification is now enforced prospectively in the PitchAPI collection pipelines. Real lineup ingestion, 60-day shot-level xG coverage, historical raw-payload re-hashing, and the 100-lock target remain incomplete. Phase 1 stays HOLD.
