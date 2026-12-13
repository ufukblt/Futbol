# V64 — Prospective lock readiness snapshot (superseding correction)

**Assessment time:** 2026-12-13 10:56:36 UTC (13:56:36 Türkiye)  
**Source evidence:** main-branch snapshot captured 2026-12-13 06:56:35 UTC; this is not a live run of the V64 remediation branch.
## 1. Current fixture inventory

- Normalized inventory: 1,752 season fixtures, 11,090 observations.
- ESPN-reconciled future fixtures still before kickoff and within the 14-day horizon at assessment time: **69**. Three of the earlier 72 matched fixtures had already passed kickoff.
- Future ESPN-reconciled fixtures: Premier League 23; La Liga 15; Bundesliga 12; Serie A 16; Ligue 1 3.

## 2. Critical source-completeness finding

On rechecking the full normalized fixture list, **all five leagues have overdue 12 December fixtures still marked `SCHEDULED_OR_UNKNOWN`**, despite those kickoffs having passed by more than six hours. The result observations therefore omit recent matchdays across the entire five-league set.

| League | Overdue unresolved fixtures | Latest result row date |
|---|---:|---|
| Premier League | 4 | 2026-12-06 |
| La Liga | 4 | 2026-12-11 |
| Bundesliga | 5 | 2026-12-11 |
| Serie A | 3 | 2026-12-11 |
| Ligue 1 | 5 | 2026-12-11 |
| **Total** | **21** | — |

These are not assumed to be completed results. They are fixtures with past kickoffs and unresolved source status. Until each is verified as completed with a score, or explicitly classified as postponed/cancelled/abandoned, the league's current-form history is incomplete.

## 3. Lock eligibility decision

- The earlier history-count-only scan found 29 fixtures passing the 10-prior-match and 14-day recency checks, with 22 remaining after excluding Premier League. **That preliminary count is superseded and must not be used as a lock candidate count.**
- The overdue unresolved fixtures occur in every league. Under the corrected per-league result completeness gate, **all five leagues are INELIGIBLE** for new Form locks from this snapshot.
- Genuine Form-only candidates: **0**.
- xG/xGA, lineups, injuries/suspensions, bookmaker odds/movement and referee observations remain 0 in the current normalized source snapshot. The 4 Dec XGMind archive is older than the 12-hour V63 source snapshot gate; xG/Harman50 remain unavailable.
- The 529-match canonical workbook ends 21 Nov and cannot be used as the only current history source for Dec fixtures. The lock pipeline previously read only that workbook; it has now been changed to consume provenance-verified normalized results and to block stale/incomplete leagues.

## 4. Code correction now applied

`create_prospective_locks.py` now:

1. Requires normalized fixtures and observations in addition to the canonical workbook and source manifests.
2. Verifies normalized fixture/result snapshot hashes and capture timestamps against the exact Open-Matchday manifest records.
3. Builds team history only from complete home/away score pairs captured no later than the prediction cutoff and from matches kicked off strictly before the cutoff.
4. Resolves Open-Matchday team names only through the explicit league/source alias registry; unresolved aliases remain excluded.
5. Blocks an entire league if the latest verified result is older than 72 hours, or if a fixture in the preceding 72 hours is overdue and still unresolved, including a fixture marked completed without a verified score.
6. Keeps xG and Harman50 NULL when the current source feed has no qualifying xG. It does not borrow old xG to manufacture a complete recent window.

Regression tests were added for overdue unresolved fixtures, completed fixtures with missing scores, stale latest results, late-captured observations, missing score pairs, alias failures and source-hash mismatch.

## 5. Current decision and next sequence

- No locks are created from the 13 Dec 06:56 UTC snapshot.
- Do not backfill locks for already-started matches or turn retrospective V26 rows into prospective locks.
- Wait for a fresh source run that reconciles all 21 overdue fixtures and verifies result completeness for each league.
- Then rerun the 10-match/14-day team-history gate, and only then create Form-only research locks. xG/Harman50 require a separate fresh PIT xG source and remain disabled.
- The target remains 100 unique genuine pre-kickoff immutable locks, at least 20 per league, across three chronological windows. Accepted genuine locks remain **0**.

**Status: LOCK READINESS BLOCKED — 0 eligible leagues, 0 candidates, 0 locks. Production HOLD.**

Evidence: [main source snapshot workflow 49079193912](https://github.com/ufukblt/Futbol/actions/runs/49079193912).

## 6. Independent upstream confirmation

Direct upstream `build_summary.json` was generated at 2026-12-12 14:19:45 UTC. Its five top-league `results_2627.csv` files confirm latest result dates: Premier League 6 Dec; La Liga, Bundesliga, Serie A and Ligue 1 11 Dec. Direct CSV inspection found no 12 Dec result rows even though the fixtures CSVs list 12 Dec matches.

This confirms the 21 unresolved fixtures are an upstream content gap, not just a local parser/reconciliation defect. The V64 feature branch already captures the upstream build summary SHA and generated time; the lock runner now checks this metadata and compares per-league latest result dates before allowing a lock.