# V155 — Bounded PitchAPI daily refresh and prospective lock result
Date: 2026-12-14
Phase 1: ACTIVE / HOLD

## Workflow
Successful run: https://github.com/ufukblt/Futbol/actions/runs/49348462870
Sanitized summary: `reports/pitchapi_live_pipeline_summary.json`
Python regression run: https://github.com/ufukblt/Futbol/actions/runs/49348462772

## Collection and integrity
- Source window: 2026-12-13 through 2026-12-14 UTC.
- 23 fixtures seen across all five target leagues.
- 48/48 HTTP payloads returned 200.
- 23 shot endpoint responses returned 200.
- 19 valid period-grouped shot payloads.
- 572 shots returned; all 572 had non-null expected goals.
- 38 teams represented.
- 0 collector errors, 0 data-shape errors, no rate-limit stop.
- Manifest integrity: 48/48 verified, 0 missing payloads, 0 SHA-256 mismatches, 0 byte-count mismatches.
- 19 match xG records normalized; 4 rejected as `SHOT_DATA_UNAVAILABLE` rather than imputed.

## History and feature build
- Historical PitchAPI rows accepted: 394.
- Current rows accepted: 19.
- Merged unique matches: 404; 9 duplicate match IDs collapsed.
- Five match IDs had changed shot-payload hashes; latest current snapshots selected with observed timestamps and hashes retained.
- Fixture reconciliation: 53/53 matched, 0 unmatched, 53 upcoming matched.
- Point-in-time features: `FEATURES_READY`; 52 upcoming fixtures cross-source reconciled; 101 team-strength rows; 0 unresolved team IDs; 0 fixture or feature rejections.
- Model drafts: 52 fixtures; 46 READY; all 52 had Form, PitchAPI xG and Harman50 tracks.

## Prospective locks
- Lock generator: 48-hour horizon enforced.
- 3 eligible lock candidates were submitted; all 3 were duplicates already present in immutable Supabase storage.
- 49 fixtures skipped because they were outside the 48-hour lock window.
- Storage response: `APPEND_ONLY_LOCKS_STORED`; 0 new locks created.
- Post-match audit: 19 matches submitted; 0 completed locks matched in this run.

## Supabase lock verification after run
A direct SQL recheck after the workflow confirmed:
- 9 unique immutable locks.
- All 9 have `locked_at_utc < kickoff_utc` and `input_cutoff_utc < kickoff_utc`.
- All five target leagues represented.
- Latest lock remains 2026-12-13 17:37:26 UTC.

No lock was fabricated. The 100-lock target remains incomplete; the next scheduled daily run can add genuinely new fixtures when they enter the 48-hour window.

## Data protection and correction
- Raw source payloads were removed from the runner; no raw payloads or forecast values were committed publicly.
- Fixed the summary writer's trailing literal `\\n`, which had made the JSON file invalid. Current `reports/pitchapi_live_pipeline_summary.json` parses as valid JSON.
- The source xG tracks remain separate; no coefficients were changed.

## Decision
Daily collection, reconciliation, feature generation, xG ingestion, shot ingestion, forecast drafting, lock generation/storage and audit all completed successfully. However, this run added no new immutable locks because every eligible candidate was a duplicate. Phase 1 remains OPEN until the real lock sample and remaining source/rights/quality gates pass.
