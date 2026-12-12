# V64 QA Test Report

## Latest verified CI
- Run: https://github.com/ufukblt/Futbol/actions/runs/49039336130
- Commit: `b191f497898195ec54531aa964de725caca7dfe8`
- Job: `unittest`
- Result: **119 tests passed**.
- The suite includes reconciliation, scoreline distribution, database schema/immutability, pre-kickoff chronology and SQLite backup/restore tests.

## V64 test coverage
- Explicit source-specific alias resolution.
- Exact league/date/home-away fixture identity.
- Score conflict, duplicate ambiguity and unmatched name handling.
- Stale OpenFootball and stale Open-Matchday snapshot blocking.
- Open-Matchday timestamp timezone and age validation.
- Independent Poisson, Dixon-Coles and bivariate Poisson probability-mass consistency.
- Score matrix, top-3/top-5, 1X2 and goal-market consistency.
- Database foreign keys, missing xG as NULL, immutable locks, prediction/snapshot chronology and lock-before-kickoff gates.
- SQLite backup/restore integrity and corrupt backup rejection.

## Failed test history and corrections
- Initial reconciliation run failed because the synthetic fixture omitted the Arsenal alias; test fixture corrected.
- Follow-up run exposed a stale-source expected-status mismatch; expected status updated to the explicit source-scoped label.
- Another run exposed a literal newline in the import line; corrected.
- Latest 119-test run passed after these corrections.

## Evidence limitations
All newly added tests use controlled/synthetic fixtures. CI success does not establish live provider coverage, license clearance, model accuracy, prospective forecast performance or profitability.
