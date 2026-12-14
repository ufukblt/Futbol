# Phase 1 data-quality addendum — V90
Date: 2026-12-14
Status: HOLD

## PitchAPI match xG snapshot audit
Live read-only Supabase query by league:
- Bundesliga: 156 rows, 72 distinct provider matches; 156 xG-complete and npxG-complete; 0 xGOT-complete; 0 observations before kickoff.
- La Liga: 181 rows, 83 distinct provider matches; 181 xG-complete and npxG-complete; 0 xGOT-complete; 0 observations before kickoff.
- Ligue 1: 155 rows, 72 distinct provider matches; 155 xG-complete and npxG-complete; 0 xGOT-complete; 0 observations before kickoff.
- Premier League: 192 rows, 89 distinct provider matches; 192 xG-complete and npxG-complete; 0 xGOT-complete; 0 observations before kickoff.
- Serie A: 190 rows, 88 distinct provider matches; 190 xG-complete and npxG-complete; 0 xGOT-complete; 0 observations before kickoff.
Total: 874 rows, 404 distinct provider matches (distinct count summed by league), 874 xG-complete, 874 npxG-complete, 0 xGOT-complete.
These are post-kickoff observed match xG snapshots. Do not use them as pre-match features. They are eligible only for historical descriptive analysis/backtesting with strict target-date separation.

## Private canonical workbook vault
Read-only query of storage.objects for bucket private-model-vault returned zero objects. The canonical workbook has not been uploaded to the approved private vault. The previously recorded local workbook hash cannot substitute for a successful private object fetch in the GitHub runner.

## Consequence
- PitchAPI is useful as a historical match/shot xG archive for tested matches, but current table rows do not demonstrate a point-in-time pre-match xG feature store.
- xGOT is not populated in these rows despite provider marketing/docs; retain UNKNOWN/UNAVAILABLE rather than infer.
- Phase 1 archive comparison against the 529 workbook remains blocked on private workbook availability and OpenPlay asset download.
- No model locks or coefficients changed.