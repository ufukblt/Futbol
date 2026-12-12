# V64 QA Test Report

## Latest verified CI
- Workflow run: https://github.com/ufukblt/Futbol/actions/runs/49038545425
- Commit tested: `141dca2a4902bf64430e54f6177ee816a561f218`
- Job: `unittest`
- Result: **104 tests passed**.
- Latest full run including scoreline-engine and database temporal-integrity tests: https://github.com/ufukblt/Futbol/actions/runs/49039062076 (**119 tests, OK** (including fresh/stale Open-Matchday snapshot timestamp checks).). (including SQLite schema/immutability tests).
- Follow-up CI for the current source registry/data dictionary commits is running separately.
- Runtime: approximately 0.160 seconds.

## V64 test coverage
- Source-specific team alias resolution.
- Exact league/date/home-away result reconciliation.
- Score conflicts remain explicit.
- Stale/unknown/future source blocks.
- Duplicate candidates remain ambiguous.
- Unapproved aliases are not fuzzy-matched.
- Venue-aware home/away sample selection.
- Strict pre-date filtering.
- Insufficient sample rejection.
- Missing xG remains missing.
- Challenger is marked NOT_EVALUATED and is not promoted.

## Evidence limitations
These are unit/regression tests using controlled fixtures and mocked provider responses. They do not prove live provider coverage, licensing, model accuracy, prospective forecast performance or profitability.

The first V64 CI run failed three reconciliation tests because the test fixture omitted the Arsenal alias. The fixture was corrected and subsequent runs passed. The initial failure remains in the audit history.
