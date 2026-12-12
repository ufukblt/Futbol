# V46 — Normalized source quality reporting foundation
Updated: 2026-12-12

## Implemented
- Added `build_source_quality_report.py` for a normalized, long-form observation table and canonical fixture table.
- Fixture input requires `match_key,league,kickoff_utc,home_team,away_team`; observation input requires `match_key,source,field,value,observed_at_utc`.
- Optional observation metadata: `evidence_status,source_event_id,source_url,snapshot_sha256`.
- Optional expected matrix CSV (`--expected`) requires `league,source,field`; this is essential to emit zero-coverage combinations even when a source has supplied no observations at all.
- Report groups coverage by league × source × field and records fixture denominator, rows observed, nonblank values, coverage percentage, duplicate observations, presence conflicts, latest observation time and field-specific freshness.
- Orphan observations and missing/naive timestamps are counted explicitly.
- Blank values remain missing; unknown freshness thresholds remain UNKNOWN; duplicate records are flagged rather than silently deduplicated.
- No fuzzy matching, alias inference, cross-source ID inference, imputation or forecast modification is performed.
- Added `test_source_quality_report.py` with tests for coverage, orphan rows, blank values, stale evidence, duplicate rows, invalid timestamps, unknown freshness and duplicate fixture keys.
- Added the test suite to GitHub Actions and included both files in push and pull-request path filters.

## Important boundary
This is a reporting foundation, not yet a production feed merger. Existing Open-Matchday, ESPN, PitchAPI and StrikerAPI payloads are not yet transformed into this normalized observation schema. The report will only measure rows supplied to it and expected combinations explicitly listed in the optional matrix; without that matrix, entirely absent source-field combinations cannot be inferred. It cannot certify source correctness, competition membership, licensing or model eligibility.

## Validation
- The test suite is wired into CI; wait for the GitHub Actions run triggered by the V46 commits before marking tests passed.
- No live API calls were made and no provider secrets were required.
- No raw third-party payloads were committed or uploaded as public artifacts.
- Canonical 529-match workbook remains untouched.
- Form, xG and Harman remain separate; model status remains HOLD / research-validation.

## Next work
1. Build deterministic adapters from existing fixture reconciliation and source manifests into the normalized fixture/observation CSVs.
2. Add explicit source-specific field mappings and preserve source IDs, retrieval timestamps, raw snapshot hashes and evidence status.
3. Verify PitchAPI and StrikerAPI response shapes against real representative responses once secure credentials/storage are available.
4. Produce five-league field coverage and freshness results; do not promote fields with unresolved provenance or licensing.
5. Only after verified data exists, test score calibration and the separate Form/xG/Harman tracks on chronological prospective locks.
