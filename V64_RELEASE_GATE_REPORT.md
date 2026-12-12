# V64 Release Gate Report — Phase 1

Decision: **PARTIALLY COMPLETE / HOLD**. Do not begin Phase 2.

## Verified repository state

- Working branch: `v64-full-system-completion`.
- PR #3: https://github.com/ufukblt/Futbol/pull/3
- PR base: `v63-prospective-lock-readiness`; draft and unmerged.
- Audited branch head at report preparation: `5662e937d7915547054d222d4f4c27358b12bfa9`.
- `main` and V63 remain unchanged. No merge to main.
- Historical model weights, prediction archives and 529-match workbook were not modified.

## Acceptance gates

| Gate | Status | Evidence |
|---|---|---|
| Preserve main/V63 and stack V64 on V63 | PASS | PR #3 draft, unmerged |
| Preserve canonical 529-match workbook | PASS | SHA-256: `20d12d701f64a0117461baedb4227410a090c152de518a07169cceed56e936d2`; 529 rows, 529 unique keys, 0 duplicates, 0 missing xG pairs, 0 negative xG rows |
| Canonical match identity | PASS IN TESTS | UTC-normalized, direction-preserving deterministic ID; league and season included |
| Five-league source alias inventory | PASS WITH LIMIT | OpenFootball 96/96 and Open-Matchday 96/96 canonical roster IDs; ESPN observed-window 94/96 |
| ESPN roster completeness | PARTIAL | Ligue 1 AJ Auxerre and Toulouse FC are not observed in persisted ESPN window; remain UNKNOWN |
| Strict Open-Matchday ↔ ESPN fixture joins | PASS FOR CURRENT WINDOW | 90/90 MATCHED; PL 27, La Liga 19, Bundesliga 17, Serie A 19, Ligue 1 8; both snapshots FRESH; kickoff delta <=15 minutes |
| All-season ESPN fixture reconciliation | OPEN | 1,662/1,752 fixtures outside current 15-day comparison window; not counted as failed matches |
| OpenFootball fresh source verification | BLOCKED | Latest five-league upstream files share commit `e6744429ee395bc86f247348c6184bb08d4eb361` dated 2026-09-22; stale under 72-hour gate |
| OpenFootball score-conflict audit | NOT EVALUATED | No eligible current OpenFootball result snapshot; compared count and score-conflict count are null, not zero |
| Structural data quality | PASS IN TESTS | 1,752 fixtures, 12,440 observations, 0 orphans, 0 invalid/missing timestamps, 165 quality groups |
| Team history features | PASS IN TESTS / RESEARCH ONLY | Last 5/10, home/away last-5, goals for/against and rest days; only prior completed matches; insufficient windows remain null; restricted source disables model ingestion |
| SQLite schema and migrations | PASS IN TEMPORARY CI DATABASE | Core tables, team/player/referee stats, provenance, UTC guards, foreign keys, integrity checks, migration checksums |
| Full normalized snapshot import | PASS IN TEMPORARY CI DATABASE | 1,752 fixtures; 12,440 observations; 661 results; 1,312 team-stat rows; 0 unmapped leagues; 0 skipped for missing provenance in latest strict run |
| Backup/restore helpers | PASS IN UNIT TESTS | SQLite backup/restore integrity and corrupt-backup rejection |
| Persistent production DB and restore drill | OPEN | No persistent production database deployed; no operational backup schedule or production restore rehearsal |
| Current licensed xG/xGA feed | FAIL / OPEN | No verified current match-level xG feed cleared for model use |
| Confirmed lineups and injury/suspension feed | FAIL / OPEN | No verified normalized current records |
| Timestamped odds and movement | FAIL / OPEN | No verified odds snapshots |
| Match-specific referee joins | OPEN | Assignments/history not verified |
| V26 numerical parity | OPEN | Workbook preserved; full parity test not run |
| 100 real prospective immutable locks | FAIL | 0 verified locks |
| Three chronological per-league prospective windows | FAIL / OPEN | Not completed |
| Model promotion / release | HOLD | No model coefficients changed or promoted |

## Latest verified CI evidence

On branch head `5662e937d7915547054d222d4f4c27358b12bfa9`:

- Python regression run: https://github.com/ufukblt/Futbol/actions/runs/49041322082 — **167 tests passed**.
- Source collector run: https://github.com/ufukblt/Futbol/actions/runs/49041321962 — **31 tests passed**.
- Strict Open-Matchday ↔ ESPN reconciliation: **90 MATCHED**, both snapshots FRESH.
- Normalized snapshot QA: **1,752 fixtures; 12,440 observations; 0 orphan rows; 0 invalid/missing timestamps; 165 groups**.
- Full SQLite import in temporary CI DB: **1,752 fixtures, 12,440 observations, 661 results, 1,312 team-stat rows**, integrity OK, no foreign-key violations.

These are infrastructure and data-quality tests, not evidence of predictive accuracy, profitability, commercial data rights or production deployment.

## Final Phase 1 decision

**Engineering baseline and data infrastructure: substantially implemented and CI-verified. Overall PHASE 1: PARTIAL / HOLD.**

Remaining blockers: a fresh eligible OpenFootball result snapshot or another independently licensed score source; resolution of two ESPN Ligue 1 roster gaps; written data rights for production model use; persistent database deployment and restore rehearsal; V26 parity and prospective lock gates. Until then, no three-source score-conflict count can be reported and no production release is authorized.
