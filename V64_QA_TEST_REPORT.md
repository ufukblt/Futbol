# V64 QA Test Report

## Latest verified CI
- Run: https://github.com/ufukblt/Futbol/actions/runs/49039859666
- Job: `unittest`
- Result: **155 tests passed**..
- Includes reconciliation freshness tests, scoreline engine, SQLite schema/migration, immutable prediction chronology, backup/restore, normalized importer and existing provider regression tests.

## V64-specific coverage
- Source-specific team alias resolution.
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

## Failed test history and corrections
- Initial reconciliation tests failed because the synthetic fixture omitted the Arsenal alias; fixture corrected.
- A later expected-status mismatch was corrected to the explicit source-scoped stale label.
- A literal newline in the import line was corrected.
- Latest 144-test CI passed after these corrections.

## Evidence limitations
Tests use controlled/synthetic fixtures. The normalized importer has not yet been executed against the full persisted 1,752-fixture snapshot in a private/authorized environment. CI success does not establish live provider coverage, license clearance, predictive accuracy, prospective performance or profitability.
