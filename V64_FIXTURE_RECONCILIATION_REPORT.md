# V64 Fixture Reconciliation Report — Phase 1

**Status: Open-Matchday ↔ ESPN strict reconciliation PASS; OpenFootball cross-source reconciliation PARTIAL / HOLD.**

## 1. Strict reconciliation execution evidence

GitHub Actions run: https://github.com/ufukblt/Futbol/actions/runs/49041530634  
Tested commit: `4658a5baee1ec7a7a2d8cbc0335932d36ce52970`

- Open-Matchday snapshot: FRESH.
- ESPN snapshot: FRESH.
- Maximum allowed snapshot age: 72 hours.
- Kickoff matching tolerance: 15 minutes.
- Current comparison-window records: **90**.
- Strict status counts: **MATCHED 90**.
- ESPN eligible matches: **90**.
- No AMBIGUOUS, KICKOFF_UNKNOWN, KICKOFF_CONFLICT or NO_ESPN_MATCH records in this 90-record comparison set.

This is a verified match for the current ESPN comparison window, not all 1,752 fixtures. The 1,662 fixtures outside the previous 15-day ESPN comparison window were not counted as failed matches.

## 2. Normalized five-league snapshot

- Normalized fixtures: **1,752**.
- Normalized observations after strict adapter run: **12,440**.
- Orphan observations: **0**.
- Missing/invalid observation timestamps: **0**.
- Source quality groups generated: **165**.

## 3. Open-Matchday source-file row counts

| League | Fixture CSV rows | Results CSV rows |
|---|---:|---:|
| Premier League | 240 | 140 |
| La Liga | 227 | 153 |
| Bundesliga | 197 | 109 |
| Serie A | 239 | 141 |
| Ligue 1 | 188 | 118 |

These are source CSV row counts, not reconciled canonical fixture counts.

## 4. Explicit alias inventory

| League | OpenFootball roster | Open-Matchday roster | ESPN observed roster |
|---|---:|---:|---:|
| Premier League | 20/20 | 20/20 | 20/20 |
| La Liga | 20/20 | 20/20 | 20/20 |
| Bundesliga | 18/18 | 18/18 | 18/18 |
| Serie A | 20/20 | 20/20 | 20/20 |
| Ligue 1 | 18/18 | 18/18 unique teams | 16/18 |

OpenFootball aliases cover the full enumerated 2026/27 roster across all five leagues. Open-Matchday aliases cover all observed fixture-roster teams. ESPN's 15-day event window covers 16/18 Ligue 1 teams; AJ Auxerre and Toulouse FC were not observed and remain unresolved for ESPN. Counts and source evidence are in `team_alias_coverage_report.json`.

The registry now rejects normalized alias collisions only when a source alias maps to different canonical targets. Duplicate spellings are allowed when targets agree.

## 5. OpenFootball and score conflicts

The V64 branch does not contain `openfootball_snapshots/latest.json`. Therefore:
- OpenFootball freshness cannot be established from a current committed manifest.
- OpenFootball ↔ Open-Matchday fixture/score reconciliation is NOT RUN.
- Compared fixture count is null.
- Score conflict count is null, NOT zero.
- OpenFootball unmatched and ambiguous counts are null, NOT zero.

Machine-readable status files:
- `reconciliation_reports/fixture_reconciliation_report_v64_phase1.json`
- `reconciliation_reports/score_conflict_report_v64_phase1.json`
- `reconciliation_reports/team_alias_coverage_report.json`

## 6. Reconciliation rules

- Both source manifests require timezone-aware retrieval timestamps.
- Snapshots older than 72 hours are STALE; missing/naive timestamps are UNKNOWN; future timestamps are FUTURE.
- ESPN kickoff parsing rejects naive timestamps.
- Exact source-scoped team identity and home/away direction are preserved.
- Date +/-1 day is only a candidate filter.
- Final MATCHED requires explicit kickoff delta within 15 minutes.
- Missing kickoff time becomes KICKOFF_UNKNOWN.
- Larger kickoff delta becomes KICKOFF_CONFLICT.
- Duplicate candidates remain AMBIGUOUS.
- No fuzzy auto-join and no source overwrites canonical data.

## 7. Remaining Phase 1 work

- Obtain a fresh eligible OpenFootball snapshot and persist its manifest/raw evidence.
- Run OpenFootball ↔ Open-Matchday exact fixture and score reconciliation; the current upstream commit is stale (2026-09-22), so score conflicts cannot yet be computed.
- Resolve ESPN Ligue 1 AJ Auxerre and Toulouse FC through an authoritative ESPN roster endpoint, not guesswork.


## Latest strict fixture join run (2026-12-13)

Both Open-Matchday and ESPN snapshots were timezone-aware and FRESH at execution. The PR CI executed the v2 reconciliation with exact league, source-specific team aliases, home/away direction and kickoff delta <=15 minutes.

| League | Strict fixture joins |
|---|---:|
| Premier League | 27 |
| La Liga | 19 |
| Bundesliga | 17 |
| Serie A | 19 |
| Ligue 1 | 8 |
| **Total** | **90** |

These 90 rows are fixture identity/kickoff joins only; they do not independently verify match scores. The other 1,662 fixtures in the full 1,752-row inventory were outside the persisted 15-day ESPN comparison window, not failed joins. OpenFootball's stale 2026/27 upstream snapshot prevents an eligible independent score comparison; score conflicts remain NOT_EVALUATED/null.


## 7. Fresh strict V2 reconciliation — verified in CI

CI run: https://github.com/ufukblt/Futbol/actions/runs/49041530634  
Commit: 4658a5baee1ec7a7a2d8cbc0335932d36ce52970

Both source snapshots were FRESH. The strict V2 reconciler produced 90 MATCHED Open-Matchday↔ESPN fixture identity joins after explicit league/source alias mapping and a kickoff delta tolerance of 15 minutes. Per-league counts:

| League | Strict MATCHED |
|---|---:|
| Premier League | 27 |
| La Liga | 19 |
| Bundesliga | 17 |
| Serie A | 19 |
| Ligue 1 | 8 |
| **Total** | **90** |

The same CI run adapted 1,752 fixtures and 12,440 observations. Source-quality QA reported 0 orphan observations and 0 invalid/missing timestamps. This validates two-source fixture identity for the comparison window only; it does not establish all-season ESPN coverage, score agreement, xG availability or three-source verification.

OpenFootball remains the missing third source: no current eligible OpenFootball manifest exists in the V64 branch. Score conflicts remain NOT_EVALUATED (null), not zero.
 

## Superseding Phase 1 evidence — latest verified branch state (2026-12-13)

The older alias-entry table and “OpenFootball Premier-League-only” note above are historical intermediate states and are superseded by the final roster audit below.

- OpenFootball identity roster: **96/96 teams mapped** across the five 2026/27 league rosters. The upstream commit is 2026-09-22 and is stale; this is identity-only evidence.
- Open-Matchday roster: **96/96 unique canonical teams mapped** from the persisted 2026/27 fixture CSV rosters.
- ESPN observed-window roster: **94/96 mapped** — PL 20/20, La Liga 20/20, Bundesliga 18/18, Serie A 20/20, Ligue 1 16/18. AJ Auxerre and Toulouse FC remain UNKNOWN/unobserved in the persisted ESPN window.
- Strict Open-Matchday ↔ ESPN joins: **90** (PL 27, La Liga 19, Bundesliga 17, Serie A 19, Ligue 1 8). They validate fixture identity and kickoff only, not scores.
- OpenFootball current result snapshot: unavailable/stale. OpenFootball fixture matches, unmatched records, ambiguities and score conflicts are **NOT_EVALUATED / null**, not zero.
- Full 1,752-row SQLite import passed in temporary CI database: 1,752 fixtures, 10,946 observations imported, 180 skipped for missing/invalid provenance, 661 match-result records, 1,312 team-stat rows; database integrity and foreign-key checks passed.
- Latest Python regression suite: 168 tests passed; source collector suite: 31 tests passed.

Machine-readable source of truth: `reconciliation_reports/team_alias_coverage_report.json`, `reconciliation_reports/fixture_reconciliation_report.json`, and `reconciliation_reports/score_conflict_report.json`.


## Superseding latest PR CI evidence — 2026-12-13

Latest verified PR head: bdb914495894e81aae77fe96bbbed8efebff5579.

- Python regression + strict snapshot QA: [run 49041397884](https://github.com/ufukblt/Futbol/actions/runs/49041397884) — 168 tests passed; strict reconciliation/normalized QA passed.
- Source collector suite: [run 49041397869](https://github.com/ufukblt/Futbol/actions/runs/49041397869) — 31 tests passed.
- Strict Open-Matchday↔ESPN fixture identity joins: 90 (PL 27, La Liga 19, Bundesliga 17, Serie A 19, Ligue 1 8); both snapshots FRESH; kickoff tolerance <=15 minutes.
- Normalized snapshot: 1,752 fixtures; 12,440 observations; 0 orphan rows; 0 invalid/missing timestamps; 165 source-quality groups.
- Full temporary SQLite import: 1,752/1,752 fixtures; 12,440/12,440 observations; 661 match-result rows; 1,312 team-stat rows; 0 skipped observations; 0 unmapped leagues; SQLite integrity and foreign-key checks passed.

This supersedes the earlier intermediate CI import result of 10,946/11,126 observations with 180 provenance skips. The latest adapter snapshot now preserves provenance for all 12,440 imported observations. The 529-match Library workbook remains separate and unmodified.



## Final superseding verification — V64 head 4658a5baee1ec7a7a2d8cbc0335932d36ce52970

- [Strict reconciliation and full import CI 49041530634](https://github.com/ufukblt/Futbol/actions/runs/49041530634) passed with 168 tests.
- Strict Open-Matchday ↔ ESPN fixture joins: 90 MATCHED (PL 27, La Liga 19, Bundesliga 17, Serie A 19, Ligue 1 8), both snapshots fresh, kickoff delta <=15 minutes.
- Generated normalized CI output: 1,752 fixtures and 12,440 observations; 0 orphan observations; 0 invalid/missing timestamps; 165 quality groups.
- Temporary SQLite import: 1,752 fixtures, 12,440 observations, 661 results and 1,312 team-stat rows; 0 provenance skips; 0 unmapped leagues; integrity/FK checks passed.
- The 90 joins are identity/kickoff verification only. No score agreement is claimed.
- OpenFootball current manifest is unavailable/stale. OpenFootball unmatched, ambiguous and score-conflict counts remain NOT_EVALUATED/null, not zero.
- Source collector tests: [49041533966](https://github.com/ufukblt/Futbol/actions/runs/49041533966), 31 passed.
- The committed historical source-quality report has 11,126 observations; the 12,440 count belongs to the generated CI adapter output. These are separate snapshots.


## Final verified CI checkpoint — 2026-12-13

- PR run: https://github.com/ufukblt/Futbol/actions/runs/49041646586 (commit c3fb03cde48c94bc663d89424e6c521d055c8278): **168 Python tests passed**, strict snapshot reconciliation and normalized QA passed.
- Source collector run: https://github.com/ufukblt/Futbol/actions/runs/49041646580: **31 tests passed**.
- Real SQLite snapshot import: 1,752/1,752 fixtures; 12,440/12,440 observations; 661 results; 1,312 team-stat rows; 0 skipped; 0 unmapped leagues; integrity and foreign-key checks clean.
- Strict Open-Matchday↔ESPN identity/kickoff joins: 90 (PL 27, La Liga 19, Bundesliga 17, Serie A 19, Ligue 1 8); both snapshots FRESH; <=15-minute kickoff delta.

This is the latest completed passing PR checkpoint at the time of this report. Any newer branch head still requires its own completed CI run before merge.
