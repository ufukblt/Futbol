# V64 QA Test Report — Phase 1

## Latest verified GitHub Actions
- Run: https://github.com/ufukblt/Futbol/actions/runs/49041530634
- Tested commit: `4658a5baee1ec7a7a2d8cbc0335932d36ce52970`
- Workflow: Python regression tests + strict snapshot reconciliation and normalized QA
- Result: **168 tests passed**
- Runtime: approximately 2.023 seconds.
- Strict reconciliation and normalized QA step: **PASS**.

## Strict persisted-snapshot validation
- Open-Matchday snapshot: FRESH.
- ESPN snapshot: FRESH.
- 72-hour source freshness gate: PASS.
- Kickoff tolerance: <=15 minutes.
- Strict reconciliation: **90/90 MATCHED** in the current comparison window.
- Per-league strict matches: Premier League 27, La Liga 19, Bundesliga 17, Serie A 19, Ligue 1 8.
- Normalized fixtures: 1,752.
- Normalized observations: 12,440.
- Orphan observations: 0.
- Missing/invalid timestamps: 0.
- Source quality groups: 165.

## Full 1,752-fixture SQLite import test
- Fixtures seen/imported: 1,752 / 1,752.
- Results imported: 661.
- Team-stat rows imported: 1,312.
- Observations seen/imported: 11,126 / 10,946.
- Observations skipped for missing/invalid provenance: 180.
- Unmapped leagues: 0.
- Database integrity: OK.
- Foreign-key violations/orphan league rows: 0.

The 180 provenance-incomplete observations were skipped rather than assigned invented timestamps or source hashes.

## Other V64 test coverage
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

## Evidence limitations
The 90/90 strict reconciliation applies only to the current ESPN comparison-window subset, not all 1,752 fixtures. The full import was performed in a temporary SQLite database, not a persistent production deployment. OpenFootball source files are stale; OpenFootball score conflicts remain NOT_COMPUTABLE. Tests do not prove current xG/lineup/odds coverage, licensing clearance, prospective model performance or profitability.
