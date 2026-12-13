# PHASE 1 — V73 Technical Reliability Update
**Verified:** 2026-12-13  
**Status:** IN PROGRESS — NOT SIGNED OFF

## Technical fixes applied

### PitchAPI shot-feed rejection classification
- A live payload inspection showed the 10 rejected shot responses had a valid `data` object and a `periods` key whose value was `null`.
- Normalization now distinguishes:
  - `SHOT_DATA_UNAVAILABLE`: `periods` exists but is null.
  - `SHOT_SCHEMA_INVALID`: the data object or periods structure is absent/invalid.
  - `SHOT_SCHEMA_UNAVAILABLE`: retained only for compatibility in older snapshots.
- Null shot data remains rejected. No xG value is imputed or converted to zero.
- Added regression coverage for null periods and privacy-safe structural diagnostics.
- Latest Python regression and source collector test workflows passed after the correction.

### Immutable PitchAPI match snapshots
- Added `public.pitchapi_match_xg_snapshots`, keyed by provider, provider match ID and ingestion run ID.
- The original `public.pitchapi_match_xg` table remains unchanged at 394 rows, all linked to its first verified ingestion run.
- Bootstrapped the new snapshot table by copying those 394 rows. A comparison found 0 mismatched rows or payload hashes.
- New `pitchapi-github-ingest` Edge Function version 7 writes new imports to the snapshot table with conflict handling set to ignore duplicates.
- `pitchapi_team_venue_strength_ready` now reads the latest immutable snapshot per provider match and retains the 3–5 game venue-specific feature rule.
- Snapshot table security: RLS enabled; anon/authenticated have no direct privileges; service_role has SELECT/INSERT only; UPDATE/DELETE privileges are absent; a database trigger rejects UPDATE/DELETE.
- The next scheduled collection must verify the first post-deployment append (a second ingestion run). That live verification is still pending.

### Quarantine-table security
- Enabled RLS on `public.pitchapi_match_xg_quarantine`.
- Confirmed 26 existing quarantine rows remain intact.
- anon/authenticated have no SELECT or INSERT privileges; no client policies were added.
- service_role retains the server-side SELECT/INSERT path and bypasses RLS.

## Verified live data state
- PitchAPI legacy first-import table: 394 matches, 394 complete xG pairs, 394 complete npxG pairs, 394 valid shot/match payload hashes.
- Match-date coverage: 2026-10-16 through 2026-12-13.
- League distribution: Premier League 87, La Liga 81, Serie A 86, Bundesliga 70, Ligue 1 70.
- xG decomposition check: maximum absolute `xG - npxG - penalty_xG` difference is 0 for both home and away.
- New append-only snapshot table bootstrap: 394 rows, 1 ingestion run, 0 differences against the legacy table.
- Latest snapshot-backed venue feature view: 192 rows, all with npxG values and 3–5 games.
- Prospective forecast locks: 9/100, represented across all five leagues; every current lock passes the stored time-order, record-hash and three-track integrity checks.
- Post-match audit rows: 0. At the last successful audit, no locked fixture had completed; this was a valid no-match outcome, not a pipeline error.
- XGMind: 7,601 rows. Independent recomputation of the database match-payload hash passed 7,601/7,601 with zero mismatches. The stored Git blob SHA matches the current upstream CSV blob, and an independent SHA-256 recomputation of the exact upstream CSV bytes matched the stored source snapshot hash `b0c9abe01b030210d79692356441880c5d985432d55ee6113ec9693751f121d0` exactly.
- OpenPlay: 0 rows; upstream endpoint remains unavailable.
- No changes were made to the 529-match main archive or model coefficients.

## Phase 1 exit status: HOLD
1. Accumulate at least 100 immutable prospective locks, with at least 20 per league and three chronological windows.
2. Verify the next scheduled PitchAPI run appends a second snapshot run through Edge Function v7 without altering the legacy table.
3. Verify new null-period rejections use `SHOT_DATA_UNAVAILABLE`.
4. Allow locked fixtures to complete, then confirm result matching in the separate append-only audit table.
5. Complete the three-window prospective scoreline evaluation before any model promotion.

**No Phase 1 sign-off and no Phase 3 transition.**
