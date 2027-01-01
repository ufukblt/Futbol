# Forecast lock final audit — V68
**Status: PARTIALLY VERIFIED / HOLD**

## Current live totals
504 locks: 390 `form-v1-last5-chronological-freshness-guard`, 39 `form-v2-strikerapi-openfootball-cc0`, 75 `pitchapi-free-form-xg-harman50-v1`.
League counts across all locks: Premier League 148; La Liga 103; Bundesliga 90; Serie A 115; Ligue 1 48.

A fresh read-only SQL check found 504/504 input_cutoff_utc < kickoff_utc and 504/504 locked_at_utc < kickoff_utc. This verifies only those stored timestamps. It does not prove every source observation timestamp was earlier than the cutoff.

## Rights ledger
Rights table currently has 2,088 audit rows. The prior qualification audit identified 39 distinct eligible Form V2 lock IDs, comprising 39 CC0 and 39 StrikerAPI decisions (two decisions per forecast). This is 39 locks, not 78. Current rights ledger also includes non-commercial, unverified public endpoint, derived-from-uncleared and PitchAPI internal-only decisions. 390 Form V1 remain excluded due to unresolved row-level source provenance/rights. 75 PitchAPI combined records are not qualified.

## Integrity quarantine
Six forecast IDs remain quarantined; no reactivation:
- pitchapi-free-eng-1-401878731
- pitchapi-free-eng-1-401879195
- pitchapi-free-esp-1-401882760
- pitchapi-free-esp-1-401882762
- pitchapi-free-esp-1-401882763
- pitchapi-free-esp-1-401882772

## Decision
Count 39 only as previously evidenced eligible baseline pending source-observation temporal re-audit. xG-only 0; Harman-only 0; combined eligible 0. Target 100 total and >=20 per league not met. No new prospective locks were created in this audit.
