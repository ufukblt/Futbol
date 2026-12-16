# Phase 1 Provider Integrity Addendum — 2026-12-16

## PitchAPI post-match xG audit

Read-only query of `public.pitchapi_match_xg` compared `observed_at_utc` with `kickoff_utc`.

| League | Rows | Complete xG | Observed before kickoff | Observed at/after kickoff |
|---|---:|---:|---:|---:|
| Bundesliga | 70 | 70 | 0 | 70 |
| La Liga | 81 | 81 | 0 | 81 |
| Ligue 1 | 70 | 70 | 0 | 70 |
| Premier League | 87 | 87 | 0 | 87 |
| Serie A | 86 | 86 | 0 | 86 |
| Total | 394 | 394 | 0 | 394 |

All 394 rows are valid match xG observations but none are point-in-time pre-kickoff observations. They must not be used as pre-match features or historical pre-match validation inputs. They may only be used for post-match analysis or future training if provider rights permit.

## Lineup snapshot audit

Read-only query of `public.pitchapi_lineup_snapshots`:

- Bundesliga: 1 PREDICTED_BOTH
- La Liga: 6 PREDICTED_BOTH
- Premier League: 6 PREDICTED_BOTH
- Serie A: 11 PREDICTED_BOTH
- Ligue 1: no rows
- Confirmed both sides: 0 rows

Latest scheduled PitchAPI lineup workflow (run 49886969807) succeeded:
- 3 matches seen in the 48-hour collection window
- 8 raw payloads, all 8 integrity verified
- 0 collector/schema errors
- 2 predicted lineup records inserted (Bundesliga 1, Serie A 1)
- 0 confirmed lineups inserted
- 62 matches skipped by eligibility/window/coverage rules

Predicted lineups remain explicitly distinct from confirmed starting XIs.

## Lock hash audit

Latest daily run 49888588520:
- 390 local forecast JSON files checked
- 390 recomputed hashes matched
- 0 failures
- Supabase form sync: 26 submitted, 0 new, 26 duplicates (already stored)

Nine additional DB-only `pitchapi-free-` forecast records are not part of the public JSON-file hash audit; the report does not claim all 399 database records were rehashed.

## Current decision

- PitchAPI match xG is excluded from pre-kickoff modeling until a genuine pre-kickoff snapshot stream is established.
- Predicted lineups may be stored as predicted only; they must not be represented as confirmed.
- No model coefficients were changed.
- Phase 1 remains open.
