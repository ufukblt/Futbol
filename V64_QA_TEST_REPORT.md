# V64 QA Test Report — Phase 1

## Latest verified GitHub Actions
- Workflow: Python regression tests + strict snapshot reconciliation and normalized QA
- Run: https://github.com/ufukblt/Futbol/actions/runs/49040925452
- Tested commit: `53a1bfb6e93159627b74df7a4b3d34c1c452ba20`
- Job: `unittest`
- Result: **167 tests passed**
- Runtime: approximately 7.069 seconds.
- Both the unit/regression suite and the real persisted-snapshot reconciliation/normalization step passed.

## Strict persisted-snapshot validation
- Open-Matchday snapshot status: FRESH.
- ESPN snapshot status: FRESH.
- Strict reconciliation: 90/90 current comparison-window records MATCHED.
- Kickoff tolerance: <=15 minutes required for MATCHED.
- Normalized fixtures: 1,752.
- Normalized observations: 12,440.
- Orphan observations: 0.
- Missing/invalid observation timestamps: 0.
- Source quality report: 165 source/field groups generated.

## V64-specific test coverage
- Source-specific team alias resolution and cross-source canonical-key equality.
- Normalized alias collision rejection.
- Exact league/date/home-away fixture identity.
- Score conflict, duplicate ambiguity and unmatched-name handling.
- Stale/unknown/future source blocking.
- Timezone-aware source manifest and ESPN kickoff parsing.
- Kickoff delta tolerance and explicit KICKOFF_UNKNOWN/KICKOFF_CONFLICT states.
- Strict prior-only feature cutoffs and missing-data behavior.
- Canonical match ID stability across equivalent UTC offsets and home/away direction.
- Fixture/observation data-quality checks.
- SQLite foreign keys, NULL preservation, UTC guards and migration tracking.
- Prediction/snapshot/kickoff chronology and immutable lock controls.
- Backup/restore integrity and corrupt-backup rejection.
- Normalized CSV-to-SQLite canonical ID mapping, provenance preservation and idempotence.
- Full 1,752-fixture normalized snapshot import into a temporary SQLite test database, with 0 orphan foreign keys.
- Existing provider, research, scoreline and prospective-lock regression suites.

## Failed-test history and corrections
Earlier CI runs exposed and corrected:
- Missing `observed_at_utc` on fixture observation rows.
- Incorrect expected-field-matrix path in the strict CI step.
- Legacy v1 reconciliation test fixtures after the adapter required v2 freshness evidence.
- Alias canonical ID mismatches and case-normalized collisions.
- Source-key/canonical-ID index mismatch in the SQLite importer.

The latest run passed both the 167 tests and the strict data QA step.

## Evidence limitations
The 90/90 result applies to the current ESPN comparison window, not all 1,752 fixtures. The full normalized snapshot import was performed in a temporary test database, not a persistent production database. Tests and this snapshot run do not prove current xG/lineup/odds coverage, license clearance for every provider, prospective forecast performance or profitability.
