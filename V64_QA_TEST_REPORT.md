# V64 QA Test Report

## Current CI evidence
- Workflow: Python regression tests.
- PR #3 workflow run: https://github.com/ufukblt/Futbol/actions/runs/49038338678
- Result: SUCCESS.
- Job: `unittest`, SUCCESS.
- The initial run (49038282508) exposed three reconciliation test failures caused by the test fixture not including the Arsenal alias. The fixture was corrected; failed jobs were rerun.
- Rerun: all configured regression tests passed. This is repository CI/unit-test evidence, not live data validation.

## Added V64 tests
- Source-specific alias resolution.
- Exact fixture + score reconciliation.
- Score conflict remains explicit.
- Stale source cannot verify results.
- Duplicate source rows remain ambiguous.
- Unapproved aliases are not fuzzy-matched.
- SQLite foreign keys.
- Locked predictions cannot be updated/deleted.
- Lock records are append-only.
- Missing xG remains SQL NULL.

## Data classification
- Unit tests use synthetic fixtures.
- No synthetic row is counted as a real prospective prediction.
- No live xG, lineup, injury or odds payload was available during this CI run.

## Known QA gaps
- Full end-to-end workflow using fresh provider snapshots not yet proven.
- Backup/restore test not yet executed against an archived production database.
- Full V26 workbook numerical parity not tested.
- Real walk-forward evaluation and prospective lock quotas remain open.
