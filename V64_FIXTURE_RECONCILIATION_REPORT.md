# V64 Fixture Reconciliation Report — Phase 1

**Status: PARTIAL / HOLD.** Open-Matchday ↔ ESPN strict fixture reconciliation passes for the overlapping event-date window. OpenFootball score reconciliation is not eligible because no fresh OpenFootball snapshot is available.

## 1. Latest source snapshots

| Source | Snapshot timestamp (UTC) | Freshness at CI execution |
|---|---|---|
| Open-Matchday | 2026-12-12 22:05:06.113140 | FRESH |
| ESPN | 2026-12-12 22:05:06.925031 | FRESH |

- Freshness policy: timezone-aware retrieval timestamp, maximum age 72 hours.
- ESPN manifest contains 90 events. Its latest event date in the current snapshot is 2026-12-21.
- Open-Matchday fixture rows are considered from the current date through the next 14 days.
- Matching tolerance: kickoff delta <=15 minutes.

## 2. Latest strict reconciliation

Verified in [GitHub Actions run 49043648607](https://github.com/ufukblt/Futbol/actions/runs/49043648607), commit `e8df2cabdd51fcd9e736da2be4e6ed559b7d1089`.

| Status | Count | Meaning |
|---|---:|---|
| MATCHED | 69 | Exact league/team identity, direction preserved, date in ESPN event window, kickoff delta <=15 minutes |
| OUTSIDE_ESPN_EVENT_WINDOW | 3 | Open-Matchday fixtures dated 2026-12-27; ESPN event feed currently ends 2026-12-21 |
| TEAM_PAIR_UNMATCHED | 0 | No true team-pair mismatch in the comparable window |
| AMBIGUOUS | 0 | No duplicate exact candidates |
| KICKOFF_UNKNOWN / KICKOFF_CONFLICT | 0 | No missing or conflicting kickoff among matched candidates |
| **Open-Matchday rows considered** | **72** | 69 compared and matched; 3 not compared due to ESPN date-window limit |

Per-league results:

| League | MATCHED | OUTSIDE ESPN window |
|---|---:|---:|
| Premier League | 23 | 3 |
| La Liga | 15 | 0 |
| Bundesliga | 12 | 0 |
| Serie A | 16 | 0 |
| Ligue 1 | 3 | 0 |
| **Total** | **69** | **3** |

The three outside-window fixtures are:
- Coventry vs Chelsea — 2026-12-27 15:00
- Man Utd vs Nott'm Forest — 2026-12-27 17:30
- Crystal Palace vs Arsenal — 2026-12-27 20:00

These are **not alias failures** and are not counted as unmatched. Their teams are observed in ESPN events on earlier dates, but the specific 27 December fixtures are beyond the ESPN event-date range in the current snapshot. The other 1,680 fixtures in the 1,752-row normalized inventory are outside the current 14-day Open-Matchday fixture comparison window and are NOT COMPARED.

## 3. Alias roster coverage

Source-specific aliases are league-scoped and preserve canonical team identity and home/away direction.

| League | OpenFootball | Open-Matchday | ESPN observed roster |
|---|---:|---:|---:|
| Premier League | 20/20 | 20/20 | 20/20 |
| La Liga | 20/20 | 20/20 | 20/20 |
| Bundesliga | 18/18 | 18/18 | 18/18 |
| Serie A | 20/20 | 20/20 | 20/20 |
| Ligue 1 | 18/18 | 18/18 | 16/18 |
| **Total** | **96/96** | **96/96 unique teams** | **94/96** |

- ESPN has not observed AJ Auxerre and Toulouse FC in the persisted event window; they remain UNKNOWN for ESPN.
- Open-Matchday has 19 Ligue 1 spellings for 18 canonical clubs because Rennes has two source spellings.
- OpenFootball aliases cover the full 2026/27 roster, but the underlying upstream commit `e6744429ee395bc86f247348c6184bb08d4eb361` dates to 2026-09-22. This is identity/roster evidence only, not a current result feed.
- Detailed evidence and source blob hashes: `reconciliation_reports/team_alias_coverage_report.json`.

## 4. Normalized data and SQLite import

The same CI run produced:

- Fixtures: **1,752**.
- Observation rows: **12,398**.
- Source-quality groups: **165**.
- Orphan observations: **0**.
- Missing/invalid observation timestamps: **0**.

The full strict-adapter output was imported into a temporary SQLite database:

- 1,752/1,752 fixtures imported.
- 12,398/12,398 observations imported.
- 661 match-result rows.
- 1,312 team-stat rows.
- 0 provenance skips.
- 0 unmapped leagues.
- SQLite integrity check: OK.
- Foreign-key check: clean.

Provider-native source record IDs are distinct from generated internal row IDs. If a provider does not expose a record ID, `source_record_id` remains NULL; internal IDs do not masquerade as provider IDs.

## 5. OpenFootball score reconciliation

- No current eligible `openfootball_snapshots/latest.json` manifest exists in V64.
- The latest known upstream roster snapshot is stale against the 72-hour freshness gate.
- OpenFootball ↔ Open-Matchday fixture and score reconciliation: **NOT_EVALUATED**.
- Compared OpenFootball fixtures: null.
- Score conflicts: null, **not zero**.
- OpenFootball unmatched and ambiguous counts: null, **not zero**.

See `reconciliation_reports/score_conflict_report.json` for the explicit status.

## 6. Reconciliation rules and tests

- Timezone-naive, missing, future or stale source timestamps cannot verify a match.
- Date proximity is only a candidate filter; it never auto-accepts a team pair.
- Team aliases are source- and league-specific; no fuzzy auto-join.
- Home/away direction is part of identity.
- A fixture outside the ESPN event-date range is OUTSIDE_ESPN_EVENT_WINDOW, not unmatched.
- Duplicate candidates remain AMBIGUOUS.
- Kickoff delta >15 minutes remains KICKOFF_CONFLICT.
- Score disagreements remain separate source evidence; no source silently overwrites another.
- The regression suite includes event-window, alias, direction, timezone, duplicate, score-conflict and leakage tests.

## 7. Remaining Phase 1 blockers

1. Obtain and persist a fresh OpenFootball snapshot with source commit/blob provenance; then run exact three-source fixture and score reconciliation.
2. Obtain authoritative ESPN evidence for AJ Auxerre and Toulouse FC, or retain them as UNKNOWN.
3. Maintain fresh ESPN event coverage for the full Open-Matchday 14-day fixture horizon; current feed ends 2026-12-21 while three Open-Matchday fixtures are dated 2026-12-27.
4. Keep licensing restrictions explicit: Open-Matchday and some historical sources are not cleared for commercial production use.

Machine-readable reports:
- `reconciliation_reports/fixture_reconciliation_report.json`
- `reconciliation_reports/score_conflict_report.json`
- `reconciliation_reports/team_alias_coverage_report.json`
