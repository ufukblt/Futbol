# V72 Forecast Lock Source Audit
## Full row-level export
`V72_FORECAST_LOCK_504_ROW_AUDIT.csv` contains 504/504 forecast records from a read-only Supabase query, ordered by kickoff and forecast ID. It preserves canonical match ID, source event ID, league, teams, kickoff, cutoff, created/locked times, model version, snapshot ID list, record SHA field, team IDs, fixture identity, explicit observation timestamps, PIT status, rights gate and derived boolean checks.

## Results
- 504/504 cutoff timestamps before kickoff.
- 504/504 lock timestamps before kickoff.
- 504/504 created timestamps before kickoff.
- 504/504 record SHA fields present (not recomputed).
- 504/504 source snapshot arrays nonempty (presence only; source content/hash chain not independently recomputed).
- 75/504 have both team IDs.
- 75/504 have explicit source observation timestamps. These are all PitchAPI locks and all explicitly say historical PIT backtest not evaluated.
- 390 Form V1 locks contain Open-Matchday and ESPN snapshot identifiers but no per-source observation timestamp field in the lock record.
- 39 Form V2 locks contain StrikerAPI + OpenFootball identifiers; StrikerAPI is paid and excluded by project constraints. Per-source observation timestamps are absent.
- 75 PitchAPI locks excluded under the provider terms gate.

## Eligibility
Strict criteria require rights-cleared source, explicit source observation before cutoff, independently verified source hash/manifest, exact match identity and no post-kickoff leakage. Current eligible count is 0. No backfilled or synthetic locks were created.
