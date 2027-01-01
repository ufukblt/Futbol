# PitchAPI cohort and temporal reconciliation — V68
**Status: PARTIALLY_FIXED / UNVERIFIED**

## Current database facts
- match_xg: 394 rows, all in ingestion run 10; observed 2026-12-13 20:33–20:37 Istanbul.
- match_xg_quarantine: 26 rows.
- match_xg_snapshots: 1,588 rows. Runs include 10, 12, 13, 18–25, 40, 45, 50, 52, 59–64, 69, 74, 83, 88.
- shot_xg_snapshots: 23,142 rows across runs 13, 18–25, 40, 45, 50, 52, 59–64, 69, 74, 83, 88.
- lineup_snapshots: 587 rows, runs 14–93; run 93 has 23 rows.
- ingestion_runs are recorded through run 93; run records carry started/completed, status and row counters.

## Historic cohort comparison
The current accumulated table explains why an earlier 403 lineup-row snapshot can differ from 587, but does not reconstruct the exact additional 184 IDs. Prior 447 match, 26 revised match, 713 selected shot, 775/775 hash, and 403/53/6 lineup cohorts have not been recovered as exact immutable ID sets. A prior count cannot be treated as the same definition as current cumulative rows. Exact reconciliation remains open.

## Temporal and hash integrity
observed_at_utc exists for snapshot rows and kickoff_utc is available for lineup/match records. A full join of all snapshot IDs to the six forecast locks' feature histories and raw payload bytes was not completed. DB hash shape checks do not constitute raw-byte hash recomputation.

## Six quarantines
All six listed forecast IDs remain QUARANTINED for FEATURE_HISTORY_CONTAINS_CONFLICTING_PITCHAPI_SNAPSHOT_HASHES. Their associated conflicting canonical match IDs are recorded in forecast_lock_integrity_audits. No conflicting snapshot hashes or observation timestamps were independently reconstructed into a complete timeline in this pass. Probable causes cannot be stated as fact; possible causes include multiple revisions, re-ingestion of changed provider payloads, or feature-history join ambiguity. Keep quarantined.

## Rights
PitchAPI rights remain internal-research-only/unverified for betting-model/production use. No production promotion or quarantine release.
