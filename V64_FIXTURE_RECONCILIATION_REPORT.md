# V64 Fixture Reconciliation Report — Phase 1

**Status: Open-Matchday ↔ ESPN strict reconciliation PASS; OpenFootball cross-source reconciliation PARTIAL / HOLD.**

## 1. Strict reconciliation execution evidence

GitHub Actions run: https://github.com/ufukblt/Futbol/actions/runs/49040925452  
Tested commit: `53a1bfb6e93159627b74df7a4b3d34c1c452ba20`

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

| League | OpenFootball | Open-Matchday | ESPN |
|---|---:|---:|---:|
| Premier League | 8 | 13 | 13 |
| La Liga | 0 | 15 | 15 |
| Bundesliga | 0 | 8 | 8 |
| Serie A | 0 | 2 | 2 |
| Ligue 1 | 0 | 14 | 14 |

Counts represent registry entries, not full team roster coverage percentages. Open-Matchday ↔ ESPN aliases are represented in all five leagues. OpenFootball aliases currently cover Premier League only.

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

- Obtain a fresh eligible OpenFootball snapshot.
- Complete OpenFootball aliases for La Liga, Bundesliga, Serie A and Ligue 1 from observed source rosters.
- Run OpenFootball ↔ Open-Matchday exact fixture and score reconciliation.
- Produce actual per-league OpenFootball matched/unmatched/ambiguous and score-conflict counts.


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

CI run: https://github.com/ufukblt/Futbol/actions/runs/49041144213  
Commit: 59c83aff584641346c0528ffe7182e655a94cb87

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
