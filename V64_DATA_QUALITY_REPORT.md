# V64 Data Quality Report — Phase 1

**Evidence snapshot:** Open-Matchday/ESPN 2026-12-12 22:05 UTC; strict CI 2026-12-12 23:37 UTC. **Status: HOLD / PARTIAL.** Structural QA and fixture-identity joins are not independent score verification.

## Fixture inventory by league (2026/27)

| League | Normalized fixtures | Strict ESPN fixture joins | Detailed-stat rows |
|---|---:|---:|---:|
| Premier League | 380 | 27 | 140 (36.8%) |
| La Liga | 380 | 19 | 151 (39.7%) |
| Bundesliga | 306 | 17 | 108 (35.3%) |
| Serie A | 380 | 19 | 140 (36.8%) |
| Ligue 1 | 306 | 8 | 117 (38.2%) |
| **Total** | **1,752** | **90** | **656** |

ESPN comparison covers a 15-day window only. 1,662 fixtures are outside the current ESPN comparison window, not automatically failed matches.

## Structural checks

- Normalized fixture rows: 1,752.
- Normalized observation rows in the strict adapter output: 12,440.
- Orphan observation rows: 0.
- Missing/invalid observation timestamps: 0.
- Detailed-stat row completeness of 98.69–100% refers only to rows that exist, not league-wide availability.
- xG/xGA, big chances, confirmed/probable lineups, injury/suspension, odds and odds movement: 0% populated in normalized observations at this snapshot; remain UNKNOWN/MISSING.
- Referee assignments are not verified.
- Source snapshot timestamps and SHA-256 are retained. Source event IDs are blank for many Open-Matchday stat observations and must not be fabricated.

## Temporal / integrity constraints

- Timestamp parser rejects naive timestamps.
- Prediction DB trigger requires source snapshot capture no later than prediction creation and prediction before kickoff.
- Completed-match statistics must not be used as pre-match inputs for the same fixture.
- Missing numeric values remain NULL/blank; no missing-to-zero conversion is permitted.

## Limitations

- Open-Matchday source snapshot is informational/non-commercial with attribution and underlying provider rights caveat; not cleared for commercial use.
- OpenFootball latest snapshot manifest is absent from the current V64 branch; independent cross-source score reconciliation cannot be run.
- Open-Matchday↔ESPN strict v2 reconciliation passed 90/90 records in the current 15-day comparison window, with fresh snapshots and kickoff delta ≤15 minutes. The 1,662 fixtures outside that window are not failed matches.
- Score-conflict count is NOT_EVALUATED, not zero.

## Verdict

Structural checks are mostly clean, but full five-league source verification, current xG, lineups, availability, odds, referee data and independent score reconciliation remain incomplete. Do not release the pipeline.

## Alias crosswalk coverage (registry inventory)

| League | OpenFootball roster aliases | Open-Matchday roster aliases | ESPN observed-window aliases |
|---|---:|---:|---:|
| Premier League | 20/20 | 20/20 | 20/20 |
| La Liga | 20/20 | 20/20 | 20/20 |
| Bundesliga | 18/18 | 18/18 | 18/18 |
| Serie A | 20/20 | 20/20 | 20/20 |
| Ligue 1 | 18/18 | 18/18 unique teams | 16/18 |

OpenFootball aliases cover the enumerated 2026/27 roster in all five leagues; upstream files are stale and not eligible for current result verification. ESPN's 15-day window did not contain AJ Auxerre or Toulouse FC, so they remain unresolved for ESPN. See `team_alias_coverage_report.json` for source evidence and canonical IDs.



## Follow-up migration/provenance update

Migration 004 adds source_record_id and source_url plus event/capture timestamps, license status and validation status where applicable across match results, team/player statistics, referee assignments, xG, odds, lineups and availability. Regression tests assert these metadata columns exist. The 529-row canonical workbook has SHA-256 `20d12d701f64a0117461baedb4227410a090c152de518a07169cceed56e936d2`; its Mac_Duzeyi sheet has 529 rows, 0 duplicate league/date/home/away keys, 0 missing home/away xG rows and 0 negative xG rows. It was not modified.

## Phase 1 engineering follow-up (2026-12-13)

- Canonical workbook independently re-read: `Mac_Duzeyi` has 529 data rows; 529 unique league/date/home/away keys; 0 duplicate keys; 0 missing home/away xG pairs; 0 negative xG pairs. SHA-256: `20d12d701f64a0117461baedb4227410a090c152de518a07169cceed56e936d2`.
- Deterministic canonical match-ID helper added. It normalizes timezone offsets to UTC, preserves home/away direction, includes league and season, and rejects naive kickoff timestamps and identical home/away IDs.
- Fail-closed fixture/observation validators added. Missing observations may be structurally valid but remain explicitly ineligible for model use; no missing-to-zero conversion.
- Source alias canonical ID consistency tests added. Premier League ESPN explicit registry now includes Arsenal and Sunderland; Manchester United uses one canonical key across the three source maps.
- Alias entry counts are not team-population coverage. OpenFootball aliases remain 8 Premier League entries and 0 entries in the other four leagues; no complete three-source five-league alias coverage claim is made.
- Full OpenFootball score reconciliation remains NOT_EVALUATED because no current eligible OpenFootball manifest is present. Score conflict count is null, not zero.

## Team match history and rest features

`team_match_history.py` now computes last-5/last-10 overall and venue-specific goals-for/goals-against summaries plus elapsed rest days. It only uses completed earlier fixtures with both scores captured no later than the prediction cutoff. Insufficient windows and missing score pairs remain NULL/incomplete. Because current Open-Matchday terms are restricted, the helper labels these features RESEARCH_ONLY_RESTRICTED_SOURCE and sets model_eligible=false.


## Canonical workbook archive rows by league

| League | Mac_Duzeyi rows |
|---|---:|
| Premier League | 107 |
| La Liga | 124 |
| Bundesliga | 88 |
| Serie A | 114 |
| Ligue 1 | 96 |
| **Total** | **529** |

Read-only integrity audit: 529 unique match keys, 0 duplicates, 0 missing home/away xG, 0 negative xG and 0 invalid/negative scores. The workbook is a Library artifact and is not stored in the public GitHub repository.

## Raw Open-Matchday source rows

| League | Fixture CSV | Results CSV |
|---|---:|---:|
| Premier League | 240 | 140 |
| La Liga | 227 | 153 |
| Bundesliga | 197 | 109 |
| Serie A | 239 | 141 |
| Ligue 1 | 188 | 118 |

These are raw source-file rows, not reconciled canonical fixture counts.

- Premier League alias coverage was expanded against the actual 2026/27 Open-Matchday fixture roster (20 distinct clubs). OpenFootball, Open-Matchday and ESPN now each have 20 explicit source-name entries mapped to the same 20 canonical IDs; the roster consistency test verifies set equality. This does not extend OpenFootball coverage to the other four leagues.


## Alias roster evidence update (2026-12-13)

| League | OpenFootball | Open-Matchday | ESPN observed window |
|---|---:|---:|---:|
| Premier League | 20/20 | 20/20 | 20/20 |
| La Liga | 20/20 | 20/20 | 20/20 |
| Bundesliga | 18/18 | 18/18 | 18/18 |
| Serie A | 20/20 | 20/20 | 20/20 |
| Ligue 1 | 18/18 | 18/18 unique teams | 16/18 |

OpenFootball names come from upstream files sharing commit `e6744429ee395bc86f247348c6184bb08d4eb361` (`2026-09-22T09:33:49Z`), stale for current match verification. ESPN's 15-day window did not contain AJ Auxerre or Toulouse FC; these remain unknown for ESPN rather than being filled by inference. Full details and blob SHAs: `reconciliation_reports/team_alias_coverage_report.json`.


## Strict source reconciliation and full import QA — 2026-12-12/13

Run: https://github.com/ufukblt/Futbol/actions/runs/49040925452

- Open-Matchday and ESPN source snapshots both passed the 72-hour freshness gate.
- Strict Open-Matchday ↔ ESPN reconciliation: 90 MATCHED out of 90 records in the current comparison window, with a maximum 15-minute kickoff delta.
- Normalized output: 1,752 fixtures and 12,440 observations.
- Orphan observations: 0.
- Missing/invalid observation timestamps: 0.
- Source quality groups: 165.
- The 1,752-fixture normalized snapshot also imported successfully into a temporary SQLite database with zero orphan league foreign keys.

This does not reconcile all 1,752 fixtures to ESPN; the 90-match result is the current comparison-window subset. OpenFootball is still absent, so score conflicts remain NOT_COMPUTABLE.

## Latest normalized CI run (2026-12-13)

- Fixtures: 1,752 (Premier League 380; La Liga 380; Bundesliga 306; Serie A 380; Ligue 1 306).
- Normalized observations: 12,440; orphan observations: 0; invalid/missing observation timestamps: 0.
- Coverage groups measured: 165.
- Strict fixture identity/kickoff joins to ESPN: 90 (PL 27; La Liga 19; Bundesliga 17; Serie A 19; Ligue 1 8). This is not score verification.
- Python regression suite: 167 passed; source collector suite: 31 passed.
- Independent score conflicts remain NOT_EVALUATED because the OpenFootball source snapshot is stale; null is not zero.


## Fresh CI snapshot QA (2026-12-12 23:37 UTC)

Run: https://github.com/ufukblt/Futbol/actions/runs/49041530634 (commit 4658a5baee1ec7a7a2d8cbc0335932d36ce52970).

- Strict Open-Matchday↔ESPN reconciliation: 90 MATCHED, with both snapshots FRESH.
- Per league: Premier League 27; La Liga 19; Bundesliga 17; Serie A 19; Ligue 1 8.
- Normalized fixtures: 1,752. Normalized observations: 12,440. Orphan observations: 0. Invalid/missing observation timestamps: 0.
- Full SQLite import test separately imported 1,752/1,752 fixtures, 10,946/11,126 source observations, 661 result rows and 1,312 team-stat rows. 180 observation rows were skipped because source SHA-256 or timezone-aware capture provenance was absent. SQLite integrity and foreign-key checks passed.

Successful import does not grant model-use or commercial rights; source evidence remains restricted/unverified.


## Superseding final Phase 1 evidence — 2026-12-13

This section supersedes earlier intermediate statements that OpenFootball aliases were limited to the Premier League and the older 11,126-observation/155-group snapshot when describing the strict adapter run.

### Five-league roster and strict joins

| League | Fixtures | OpenFootball roster aliases | Open-Matchday roster aliases | ESPN observed-window aliases | Strict ESPN fixture joins |
|---|---:|---:|---:|---:|---:|
| Premier League | 380 | 20/20 | 20/20 | 20/20 | 27 |
| La Liga | 380 | 20/20 | 20/20 | 20/20 | 19 |
| Bundesliga | 306 | 18/18 | 18/18 | 18/18 | 17 |
| Serie A | 380 | 20/20 | 20/20 | 20/20 | 19 |
| Ligue 1 | 306 | 18/18 | 18/18 unique teams | 16/18 | 8 |
| **Total** | **1,752** | **96/96** | **96/96** | **94/96** | **90** |

OpenFootball's 96/96 alias map is based on stale upstream roster files (2026-09-22); it proves identity crosswalk coverage only, not current fixtures/results. ESPN's two unobserved Ligue 1 clubs remain unresolved.

### Strict normalized adapter and database import

- Strict adapter CI output: 1,752 fixtures, 12,440 observations, 0 orphan observations, 0 missing/invalid observation timestamps, 165 source-quality groups.
- Strict ESPN joins: 90/90 records in the persisted 15-day comparison window; PL 27, La Liga 19, Bundesliga 17, Serie A 19, Ligue 1 8. Not score verification.
- Temporary SQLite import: 1,752/1,752 fixtures imported; 10,946 observations imported; 180 observations skipped for absent/invalid provenance; 661 results; 1,312 team-stat rows; 0 unmapped leagues; integrity check OK; no foreign-key violations.
- The 180 skipped observations are intentionally not assigned fabricated source hashes or timestamps.
- CI: 167 Python regression tests and 31 source-collector tests passed on the latest verified branch head.

### Score and model-input limitations

OpenFootball current score comparison remains NOT_EVALUATED because its upstream snapshot is stale/unavailable. Score conflict count is null, not zero. The normalized snapshot still has no verified current xG/xGA, confirmed/probable lineups, injuries/suspensions, bookmaker odds/movement or match-specific referee assignments. Open-Matchday data remains restricted/non-commercial and is research-only pending license clearance.

The original 529-match workbook remains read-only and unchanged: 529 unique match keys, 0 duplicates, 0 missing home/away xG pairs, 0 negative xG pairs; SHA-256 `20d12d701f64a0117461baedb4227410a090c152de518a07169cceed56e936d2`.


## Superseding CI import evidence — 2026-12-13

Latest verified strict CI: [run 49041530634](https://github.com/ufukblt/Futbol/actions/runs/49041530634), 167 regression tests passed. This supersedes earlier import totals of 10,946 imported / 180 skipped:

- Open-Matchday and ESPN snapshots: FRESH.
- Strict fixture identity/kickoff joins: 90 MATCHED (PL 27; La Liga 19; Bundesliga 17; Serie A 19; Ligue 1 8); no unmatched/ambiguous/conflicting records in this 90-row comparison set.
- Normalized fixtures: 1,752; observations: 12,440; orphan observations: 0; invalid/missing timestamps: 0; quality groups: 165.
- Temporary SQLite import: 1,752 fixtures, 12,440 observations, 661 results and 1,312 team-stat rows; 0 unmapped leagues; 0 observations skipped for missing provenance; integrity OK and foreign-key check clean.
- Source collector tests: [run 49041321962](https://github.com/ufukblt/Futbol/actions/runs/49041321962), 31 passed.

This remains a temporary CI database, not a persistent production deployment. The 90 joins validate fixture identity/kickoff only, not score agreement. The other 1,662 fixtures are outside the persisted 15-day ESPN comparison window, not unmatched.

The canonical 529-match workbook was independently re-read: 529 data rows, 529 unique league/date/home/away keys, 0 duplicates, 0 missing home/away xG pairs, 0 negative xG pairs. SHA-256 remains `20d12d701f64a0117461baedb4227410a090c152de518a07169cceed56e936d2`.

OpenFootball's five league files still have latest upstream commit 2026-09-22. Therefore current OpenFootball fixture/result comparison and score-conflict count remain NOT_EVALUATED/null, not zero.


## Superseding latest PR CI evidence — 2026-12-13

Latest verified PR head: bdb914495894e81aae77fe96bbbed8efebff5579.

- Python regression + strict snapshot QA: [run 49041397884](https://github.com/ufukblt/Futbol/actions/runs/49041397884) — 168 tests passed; strict reconciliation/normalized QA passed.
- Source collector suite: [run 49041397869](https://github.com/ufukblt/Futbol/actions/runs/49041397869) — 31 tests passed.
- Strict Open-Matchday↔ESPN fixture identity joins: 90 (PL 27, La Liga 19, Bundesliga 17, Serie A 19, Ligue 1 8); both snapshots FRESH; kickoff tolerance <=15 minutes.
- Normalized snapshot: 1,752 fixtures; 12,440 observations; 0 orphan rows; 0 invalid/missing timestamps; 165 source-quality groups.
- Full temporary SQLite import: 1,752/1,752 fixtures; 12,440/12,440 observations; 661 match-result rows; 1,312 team-stat rows; 0 skipped observations; 0 unmapped leagues; SQLite integrity and foreign-key checks passed.

This supersedes the earlier intermediate CI import result of 10,946/11,126 observations with 180 provenance skips. The latest adapter snapshot now preserves provenance for all 12,440 imported observations. The 529-match Library workbook remains separate and unmodified.



## Final superseding CI evidence — V64 head 4658a5baee1ec7a7a2d8cbc0335932d36ce52970

- [Regression/integration run 49041530634](https://github.com/ufukblt/Futbol/actions/runs/49041530634): 168 tests passed.
- [Source collector run 49041533966](https://github.com/ufukblt/Futbol/actions/runs/49041533966): 31 tests passed.
- Generated CI adapter output: 1,752 fixtures, 12,440 observations, 0 orphan rows, 0 invalid/missing timestamps, 165 quality groups.
- Temporary SQLite import: 1,752 fixtures, 12,440 observations, 661 results, 1,312 team-stat rows; 0 provenance skips; 0 unmapped leagues; integrity and FK checks passed.
- Strict identity/kickoff reconciliation: 90 matches in the current ESPN comparison window (PL 27, La Liga 19, Bundesliga 17, Serie A 19, Ligue 1 8); it is not score verification.
- The committed `normalized_data/source_quality_report.json` is an older persisted snapshot (11,126 observations). The 12,440 count is from the CI-generated adapter output; these are distinct evidence artifacts.
- The canonical 529-match workbook audit remains unchanged: 529 unique fixtures, no duplicate keys, no missing/negative xG, SHA-256 `20d12d701f64a0117461baedb4227410a090c152de518a07169cceed56e936d2`.

OpenFootball remains stale/unavailable for an eligible current comparison. Score conflicts remain NOT_EVALUATED/null, not zero. No current xG, lineup, injury, odds or referee coverage is inferred from these structural tests. Phase 1 remains HOLD.


## Final verified CI checkpoint — 2026-12-13

- PR run: https://github.com/ufukblt/Futbol/actions/runs/49043065457 (commit cb02b50506d88fc6149d8eeeb1e857a7b7ea8e5b): **177 Python tests passed**, strict snapshot reconciliation and normalized QA passed.
- Source collector run: https://github.com/ufukblt/Futbol/actions/runs/49043069502: **31 tests passed**.
- Real SQLite snapshot import: 1,752/1,752 fixtures; 12,440/12,440 observations; 661 results; 1,312 team-stat rows; 0 skipped; 0 unmapped leagues; integrity and foreign-key checks clean.
- Strict Open-Matchday↔ESPN identity/kickoff joins: 90 (PL 27, La Liga 19, Bundesliga 17, Serie A 19, Ligue 1 8); both snapshots FRESH; <=15-minute kickoff delta.

This is the latest completed passing PR checkpoint at the time of this report. Any newer branch head still requires its own completed CI run before merge.


## Superseding final Phase 1 CI evidence — 2026-12-13

- Verified V64 PR head: `cb02b50506d88fc6149d8eeeb1e857a7b7ea8e5b`.
- Python regression and strict snapshot QA: [run 49043065457](https://github.com/ufukblt/Futbol/actions/runs/49043065457), **177 tests passed**.
- Source collector regression: [run 49043069502](https://github.com/ufukblt/Futbol/actions/runs/49043069502), **31 tests passed**.
- Temporary SQLite integration: 1,752/1,752 fixtures; 12,440/12,440 observations; 661 results; 1,312 team-stat rows; 0 provenance skips; 0 unmapped leagues; integrity OK; foreign-key check clean.
- Migrations 006–008 add relational consistency, internal-vs-provider record identity and UTC timestamp guards for participant evidence.
- This does not change the unresolved OpenFootball score reconciliation, licensing, live xG/lineup/availability/odds/referee, persistent deployment or prospective-lock blockers.


## Latest superseding strict snapshot QA — 2026-12-13 00:05 UTC

[CI run 49043648607](https://github.com/ufukblt/Futbol/actions/runs/49043648607) passed **180 tests**. Source collector regression [run 49043648648](https://github.com/ufukblt/Futbol/actions/runs/49043648648) passed **31 tests**.

- 1,752 fixtures.
- 12,398 normalized observations.
- 0 orphan observations.
- 0 missing/invalid observation timestamps.
- 165 source-quality groups.
- Full temporary SQLite import: 12,398/12,398 observations, 661 results, 1,312 team-stat rows, 0 provenance skips, 0 unmapped leagues, integrity OK and clean foreign-key check.

Current Open-Matchday ↔ ESPN window: 69 strict matches; 3 Open-Matchday fixtures dated 2026-12-27 are OUTSIDE_ESPN_EVENT_WINDOW because the ESPN event snapshot ends 2026-12-26. These are not team alias mismatches. The 1,680 remaining fixtures in the 1,752-row inventory are outside the current 14-day fixture horizon and NOT COMPARED.
