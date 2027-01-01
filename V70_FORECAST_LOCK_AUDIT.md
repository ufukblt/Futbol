# V70 Forecast Lock Audit
Status: PARTIALLY VERIFIED

## Current counts
504 locks:
- Form V1: 390
- Form V2: 39
- PitchAPI combined: 75

League counts: Premier League 148; La Liga 103; Bundesliga 90; Serie A 115; Ligue 1 48.

Live timestamp query:
- 504/504 input_cutoff_utc < kickoff_utc.
- 504/504 locked_at_utc < kickoff_utc.
- 504/504 created_at_utc < kickoff_utc.

Rights audit table: 2,088 rows across 504 distinct forecasts. This must not be interpreted as 2,088 eligible locks.

## Important limitation
The timing check does not prove each source observation was available before the input cutoff. Source-level observation timestamps, snapshot linkage, rights and hashes still require per-lock reconciliation.

Prior qualified Form V2 baseline was 39 distinct rights-cleared Form-only locks, not 78. Target >=100 total eligible locks and >=20 per league remains unmet. No retrospective lock creation.
