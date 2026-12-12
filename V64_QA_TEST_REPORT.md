# V64 QA Test Report — Phase 1

## Latest verified GitHub Actions
- Workflow: Python regression tests
- Run: https://github.com/ufukblt/Futbol/actions/runs/49040473815
- Tested branch head: `d9b088de054d722472647388f0dc8e9cd2f87f96`
- Job: `unittest`
- Result: **155 tests passed**
- Runtime: approximately 0.685 seconds.

## V64-specific test coverage
- Exact league/date/home-away fixture identity and source-scoped aliases.
- Cross-source canonical team IDs for reviewed Premier League variants.
- Normalized alias collisions rejected only when one alias resolves to different canonical targets.
- Stale/unknown/future OpenFootball and Open-Matchday source blocking.
- Timezone-aware source manifest and ESPN kickoff parsing.
- Kickoff delta tolerance and explicit KICKOFF_UNKNOWN/KICKOFF_CONFLICT states.
- Strictly prior-only feature cutoffs and missing-data behavior.
- Canonical match ID stability across equivalent UTC offsets and home/away direction.
- Fixture/observation data-quality checks.
- SQLite foreign keys, NULL preservation, UTC guards and migration tracking.
- Prediction/snapshot/kickoff chronology and immutable lock controls.
- Backup/restore integrity and corrupt-backup rejection.
- Normalized CSV-to-SQLite canonical ID mapping, provenance preservation and idempotence.
- Existing provider, research, scoreline and prospective-lock regression suites.

## Failed-test history and corrections
Earlier CI attempts exposed:
- Alias registry entries with different canonical keys for the same club.
- Case-variant alias collisions incorrectly rejected even when targets agreed.
- Importer source-key vs canonical-ID indexing mismatch.
- Legacy v1 candidate reconciliation fixtures in tests after the adapter required v2 freshness evidence.
- Stale test expectations for the canonical Manchester United key.

These were corrected in code/tests. The latest 155-test run is green.

## Evidence limitations
Tests use controlled fixtures and synthetic provider responses. They do not prove live provider rights, current xG/lineup/odds coverage, actual strict reconciliation execution, full 1,752-row production import, prospective forecast performance or profitability.
