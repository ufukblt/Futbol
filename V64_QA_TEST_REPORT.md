# V64 QA Test Report — Phase 1

## Latest verified GitHub Actions
- Run: https://github.com/ufukblt/Futbol/actions/runs/49041621093
- Tested commit: `ebe18f0bb4710a9a085e7f283eaee8dd16e76deb`
- Workflow: Python regression tests + strict snapshot reconciliation and normalized QA
- Result: **168 tests passed**
- Runtime: approximately 2.224 seconds.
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



## Final superseding verification — V64 head ebe18f0bb4710a9a085e7f283eaee8dd16e76deb

The earlier 11,126-row / 180-skipped import figures above are historical intermediate results and are superseded by this run.

- Python regression + strict snapshot integration: [GitHub Actions 49041621093](https://github.com/ufukblt/Futbol/actions/runs/49041621093) — **168 tests passed**, 0 failures.
- Source collector suite: [GitHub Actions 49041533966](https://github.com/ufukblt/Futbol/actions/runs/49041533966) — **31 tests passed**, 0 failures.
- Strict Open-Matchday ↔ ESPN reconciliation: **90/90 MATCHED** within the current comparison window; PL 27, La Liga 19, Bundesliga 17, Serie A 19, Ligue 1 8. Both snapshots FRESH; kickoff tolerance <=15 minutes.
- Generated normalized CI snapshot: 1,752 fixtures; 12,440 observations; 0 orphan observations; 0 invalid/missing timestamps; 165 source-quality groups.
- Temporary SQLite import: 1,752/1,752 fixtures; 12,440/12,440 observations; 661 results; 1,312 team-stat rows; 0 provenance skips; 0 unmapped leagues; integrity OK; foreign-key check clean.
- Canonical 529-match Library workbook: 529 data rows, 529 unique league/date/home/away keys, 0 duplicates, 0 missing home/away xG pairs, 0 negative xG rows. SHA-256 unchanged: `20d12d701f64a0117461baedb4227410a090c152de518a07169cceed56e936d2`.

The 12,440 observation count is the generated CI adapter output. The committed historical `normalized_data/source_quality_report.json` remains a separate older snapshot with 11,126 observation rows; do not conflate the two. The temporary database is discarded after CI and is not a persistent production deployment. OpenFootball score conflicts remain NOT_EVALUATED/null because no eligible fresh OpenFootball snapshot exists.


## Final verified CI checkpoint — 2026-12-13

- PR run: https://github.com/ufukblt/Futbol/actions/runs/49041646586 (commit c3fb03cde48c94bc663d89424e6c521d055c8278): **168 Python tests passed**, strict snapshot reconciliation and normalized QA passed.
- Source collector run: https://github.com/ufukblt/Futbol/actions/runs/49041646580: **31 tests passed**.
- Real SQLite snapshot import: 1,752/1,752 fixtures; 12,440/12,440 observations; 661 results; 1,312 team-stat rows; 0 skipped; 0 unmapped leagues; integrity and foreign-key checks clean.
- Strict Open-Matchday↔ESPN identity/kickoff joins: 90 (PL 27, La Liga 19, Bundesliga 17, Serie A 19, Ligue 1 8); both snapshots FRESH; <=15-minute kickoff delta.

This is the latest completed passing PR checkpoint at the time of this report. Any newer branch head still requires its own completed CI run before merge.
