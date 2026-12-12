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


## Latest verified branch head QA — 2026-12-13

- V64 head: `5662e937d7915547054d222d4f4c27358b12bfa9`.
- Python regression run: [49041322082](https://github.com/ufukblt/Futbol/actions/runs/49041322082) — **167 tests passed**, 0 failures.
- Source collector run: [49041321962](https://github.com/ufukblt/Futbol/actions/runs/49041321962) — **31 tests passed**, 0 failures.
- Full normalized snapshot integration test: 1,752/1,752 fixtures imported into temporary SQLite; 10,946 observations imported, 180 skipped for missing/invalid provenance, 661 results, 1,312 team-stat rows, integrity OK and foreign-key check clean.
- Strict reconciliation: 90/90 Open-Matchday ↔ ESPN fixture identity/kickoff joins, all within 15-minute tolerance; not score verification.
- OpenFootball score comparison: NOT_EVALUATED/null because source is stale/unavailable.
- Synthetic/unit tests do not prove live data freshness beyond the captured snapshot, licensing permission, model accuracy, or profitability.

- Full normalized import evidence: 1,752/1,752 fixtures; 10,946/11,126 observations imported; 180 skipped for missing provenance; 661 results; 1,312 team-stat rows; SQLite integrity OK and no FK violations. Temporary CI database only.


## Superseding latest PR CI evidence — 2026-12-13

Latest verified PR head: bdb914495894e81aae77fe96bbbed8efebff5579.

- Python regression + strict snapshot QA: [run 49041397884](https://github.com/ufukblt/Futbol/actions/runs/49041397884) — 167 tests passed; strict reconciliation/normalized QA passed.
- Source collector suite: [run 49041397869](https://github.com/ufukblt/Futbol/actions/runs/49041397869) — 31 tests passed.
- Strict Open-Matchday↔ESPN fixture identity joins: 90 (PL 27, La Liga 19, Bundesliga 17, Serie A 19, Ligue 1 8); both snapshots FRESH; kickoff tolerance <=15 minutes.
- Normalized snapshot: 1,752 fixtures; 12,440 observations; 0 orphan rows; 0 invalid/missing timestamps; 165 source-quality groups.
- Full temporary SQLite import: 1,752/1,752 fixtures; 12,440/12,440 observations; 661 match-result rows; 1,312 team-stat rows; 0 skipped observations; 0 unmapped leagues; SQLite integrity and foreign-key checks passed.

This supersedes the earlier intermediate CI import result of 10,946/11,126 observations with 180 provenance skips. The latest adapter snapshot now preserves provenance for all 12,440 imported observations. The 529-match Library workbook remains separate and unmodified.
