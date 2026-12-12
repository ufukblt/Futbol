# V64 QA Test Report

## Latest verified CI
- Run: https://github.com/ufukblt/Futbol/actions/runs/49040450744
- Job: `unittest`
- Result: **155 tests passed**.
- Includes source reconciliation freshness, alias crosswalk, scoreline engine, SQLite schema/migrations, temporal integrity, backup/restore, normalized importer and existing provider regression tests.

## V64-specific coverage
- Source-specific team alias resolution and cross-source canonical-key equality.
- Normalized alias collision rejection.
- Exact league/date/home-away fixture identity.
- Score conflict, duplicate ambiguity and unmatched-name handling.
- Stale OpenFootball and stale Open-Matchday source blocking.
- Open-Matchday timezone, freshness, stale and future snapshot checks.
- Poisson, Dixon-Coles and bivariate Poisson probability consistency.
- Score matrix, top-3/top-5, 1X2 and goal-market consistency.
- Database foreign keys, NULL xG preservation, append-only locks, prediction/snapshot chronology and lock-before-kickoff constraints.
- Ordered SQL migration tracking and team/player/referee tables.
- SQLite backup/restore integrity and corrupt-backup rejection.
- Normalized CSV-to-SQLite import, provenance preservation, NULL fields and idempotence.
- Freshness-aware Open-Matchday/ESPN reconciliation adapter tests.

## Failed test history and corrections
- Initial reconciliation tests failed because the synthetic fixture omitted an approved alias; corrected.
- Stale-source expected status and timestamp test imports corrected.
- Alias canonical IDs unified across OpenFootball/Open-Matchday/ESPN; normalized duplicate aliases removed.
- Legacy reconciliation test updated to assert V2 rejection; duplicate fixture test now supplies a valid V2 manifest to reach duplicate-key validation.
- Latest 155-test CI passed after corrections.

## Evidence limitations
Tests use controlled/synthetic fixtures. The normalized importer has not yet been executed against the full persisted 1,752-fixture snapshot in an authorized private environment. CI success does not establish live provider coverage, license clearance, predictive accuracy, prospective performance or profitability.
