# V64 Fixture Reconciliation Report — Phase 1

**Status: PARTIAL / HOLD.** Reconciliation code is stricter, but a current OpenFootball snapshot is not present in the V64 branch, so a complete three-source run cannot be claimed.

## 1. Current persisted source snapshots

- Open-Matchday snapshot: 2026-12-12 22:05:06 UTC.
- ESPN snapshot: 2026-12-12 22:05:06 UTC.
- Open-Matchday files fetched: 15/15.
- Normalized fixture rows: 1,752.
- Normalized observations: 11,126.
- Orphan observations: 0.
- Missing/invalid observation timestamps: 0.
- ESPN event set in comparison window: 90.
- Prior persisted reconciliation reported 90 name/date candidates; 1,662 fixtures were outside that comparison window.

The previous 90-candidate report predates the V64 15-minute kickoff gate. It must not be re-labelled as 90 newly verified strict matches.

## 2. Open-Matchday source-file row counts

| League | Fixture CSV rows | Results CSV rows |
|---|---:|---:|
| Premier League | 240 | 140 |
| La Liga | 227 | 153 |
| Bundesliga | 197 | 109 |
| Serie A | 239 | 141 |
| Ligue 1 | 188 | 118 |

These are source CSV row counts, not reconciled canonical fixture counts.

## 3. Explicit alias inventory

| League | OpenFootball | Open-Matchday | ESPN |
|---|---:|---:|---:|
| Premier League | 8 | 19 | 11 |
| La Liga | 0 | 15 | 15 |
| Bundesliga | 0 | 8 | 8 |
| Serie A | 0 | 2 | 2 |
| Ligue 1 | 0 | 14 | 14 |

Counts represent registry entries, not complete team roster coverage percentages. Open-Matchday ↔ ESPN aliases are explicitly represented in all five leagues. OpenFootball aliases currently cover only Premier League.

The alias registry was corrected so source variants for Coventry, Hull, Ipswich, Leeds and Manchester United resolve to shared canonical IDs. A normalized alias collision is rejected if the same alias key maps to different teams. Duplicate spellings are allowed only when targets agree.

## 4. Reconciliation rules implemented

- Both Open-Matchday and ESPN source manifests require timezone-aware retrieval timestamps.
- Snapshots older than 72 hours are STALE; missing/naive timestamps are UNKNOWN; future timestamps are FUTURE.
- ESPN kickoff parsing rejects naive timestamps.
- Exact league, source-scoped team identity and home/away direction are preserved.
- Date +/-1 day is only a candidate filter.
- Final MATCHED requires an explicit kickoff delta within 15 minutes.
- Missing kickoff time becomes KICKOFF_UNKNOWN.
- Larger kickoff delta becomes KICKOFF_CONFLICT.
- Ambiguous duplicate candidates remain AMBIGUOUS.
- No fuzzy auto-join and no source overwrites canonical data.

The V64 strict Open-Matchday ↔ ESPN logic has unit tests for freshness, naive timestamps, kickoff parsing and time-delta tolerance. It has not yet been executed against the persisted live snapshot after the new 15-minute gate.

## 5. OpenFootball and score conflicts

The V64 branch does not contain `openfootball_snapshots/latest.json`. Therefore:
- OpenFootball freshness cannot be established from a current committed manifest.
- Full OpenFootball ↔ Open-Matchday reconciliation is NOT RUN.
- Compared fixture count is null.
- Score conflict count is null, NOT zero.
- Unmatched and ambiguous counts are null, NOT zero.

Machine-readable status files:
- `reconciliation_reports/fixture_reconciliation_report_v64_phase1.json`
- `reconciliation_reports/score_conflict_report_v64_phase1.json`
- `reconciliation_reports/team_alias_coverage_report.json`

## 6. Remaining Phase 1 work

- Run strict Open-Matchday ↔ ESPN reconciliation on a fresh persisted snapshot.
- Obtain a fresh OpenFootball upstream snapshot and commit its manifest/raw bytes only where permitted.
- Complete OpenFootball aliases for La Liga, Bundesliga, Serie A and Ligue 1 from observed source rosters.
- Produce actual per-league matched/unmatched/ambiguous and score-conflict counts.
- Keep every unresolved identity as UNKNOWN/UNMATCHED; do not infer.

