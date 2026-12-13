# PHASE 1 PROGRESS V76 — 2026-12-14

## Status
**PHASE 1: HOLD.** No Phase 2/3 transition, no model promotion, no coefficient changes.

## 1. PitchAPI payload preparation fix
- The normalized match payload schema is `pitchapi-match-team-xg-v1` and stores match rows under `matches`.
- `prepare_pitchapi_match_payload.py` incorrectly expected `records`; corrected to validate the schema and read `matches`.
- Updated `test_prepare_pitchapi_match_payload.py` fixtures for the actual normalized schema, malformed inputs, empty match arrays and payload size guard.
- Regression workflow `49167371070` passed after the fix; follow-up regression workflow `49167612544` also passed.
- Commit for the payload/schema fix: `dbdbc5c2a07a7dac22a6243a6082490ff7c6faa6`.

## 2. Daily quota protection
- Changed the PitchAPI scheduled workflow from a repeated 60-day pull to a bounded prior-UTC-day/current-UTC-day collection.
- Added optional paired `from_date` and `to_date` inputs for explicit manual backfills.
- Workflow schedule remains 03:15 UTC (06:15 Türkiye); lineup workflow remains 03:45 UTC (06:45 Türkiye).
- The one-time bounded verification run `49167612412` was attempted at 2026-12-13 21:41 UTC and failed with provider response `429 DAILY_QUOTA_EXCEEDED`. Provider message states quota resets at 00:00 UTC. This attempt occurred before reset; collector stopped before normalization/ingestion and no Supabase write was made.
- Do not retry before the scheduled post-reset run. Scheduled daily run has not yet been observed at the time of this report (local time was 00:41 Türkiye).

## 3. Current database evidence (unchanged by failed attempt)
- PitchAPI match snapshots: 855 rows / 401 distinct provider matches.
- PitchAPI shot snapshots: 1,786 rows / 61 distinct provider matches.
- PitchAPI lineup snapshots: 0 rows.
- Immutable prospective forecast locks: 9 rows.
- Post-match audits: 2 rows.
- Ingestion run 12: 400 match-level rows in the 60-day window 2026-10-14 through 2026-12-13, but zero shot rows. It is not 60-day shot-xG coverage.
- Ingestion run 13: 61 accepted matches and 1,786 shot rows in the 7-day window 2026-12-06 through 2026-12-13; 3 matches rejected as `SHOT_DATA_UNAVAILABLE`. All 61 accepted matches passed per-match shot-count and xG-sum reconciliation.
- Stored SHA-256 fields pass 64-character lowercase hexadecimal format checks. Recomputing SHA-256 from original raw payload bytes remains pending; format validation is not cryptographic re-verification.

## 4. Registry correction
- Updated Supabase `football_data_source_registry` PitchAPI row to explicitly distinguish 60-day match-only coverage from 7-day shot-level coverage.
- Replaced stale metadata with current ingestion IDs, counts, quota status, schedule, hash-verification status and rights restrictions.
- PitchAPI remains isolated private research pending written provider clarification; it is not represented as a licensed betting feed.
- 11footy remains a separate non-commercial historical research candidate under CC BY-NC 4.0. Its release data is not a current live/pre-match feed and must not be mixed with PitchAPI or XGMind.

## 5. Next actions
1. Verify the scheduled PitchAPI run after the provider quota reset; check the GitHub job logs and confirm whether it writes a new Supabase ingestion run.
2. Verify the 06:45 Türkiye lineup workflow and its first actual lineup rows. Until then, lineups remain UNKNOWN.
3. Plan a bounded, quota-aware historical shot backfill; do not repeat a full 60-day request daily.
4. Recompute raw-payload SHA-256 values where original bytes are available and compare with stored manifests.
5. Keep 9/100 forecast locks as the current verified count; target at least 20 per league and 100 total, with chronological evaluation.
6. Preserve the 529-match canonical workbook and its existing source-rights restrictions; do not publish it to the public repository.

## Evidence
- PitchAPI bounded one-time attempt (quota failure before ingestion): https://github.com/ufukblt/Futbol/actions/runs/49167612412
- Regression tests after latest fixes: https://github.com/ufukblt/Futbol/actions/runs/49167612544
- 11footy dataset and release details: https://github.com/fm-devlab/11footy-dataset
- 11footy licence: https://creativecommons.org/licenses/by-nc/4.0/legalcode
