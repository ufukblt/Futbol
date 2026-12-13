# V64 PHASE 1 — System Baseline & Data Infrastructure Final Report

**Report date:** 2026-12-13  
**Repository:** https://github.com/ufukblt/Futbol  
**Implementation branch:** `v64-full-system-completion`  
**PR:** https://github.com/ufukblt/Futbol/pull/3  
**Verified PR head at report time:** `cb02b50506d88fc6149d8eeeb1e857a7b7ea8e5b`  
**PR state:** Draft, open, unmerged; base `v63-prospective-lock-readiness`  
**Decision:** **PHASE 1 PARTIAL — HOLD. Do not start PHASE 2.**

## 1. Executive result

Phase 1 has materially improved the repository's fixture identity, source provenance, data-quality checks, SQLite schema, and regression coverage. The latest PR-head CI is green: **177 Python regression tests and 31 source-collector tests passed**.

This is not a production release. The Open-Matchday↔ESPN identity join is verified only for the current 15-day comparison window. OpenFootball's 2026/27 roster files are stale, and no fresh eligible OpenFootball result snapshot is available; therefore three-source score reconciliation and score-conflict counting remain unevaluated. Current licensed xG, lineups, availability, odds and referee coverage are not established.

## 2. Repository and archive integrity

- V64 remains isolated on `v64-full-system-completion`; PR #3 remains draft and unmerged.
- PR #3 is stacked on V63 (`v63-prospective-lock-readiness`), not merged into main.
- No main-branch write was performed for this phase.
- The canonical 529-match workbook was inspected read-only:
  - 529 data rows in `Mac_Duzeyi`.
  - 529 unique league/date/home/away fixture keys.
  - 0 duplicate fixture keys.
  - 0 missing home/away xG pairs.
  - 0 negative xG pairs.
  - SHA-256: `20d12d701f64a0117461baedb4227410a090c152de518a07169cceed56e936d2`.
- The workbook, historical model archives, prediction records and model coefficients were not modified or promoted.

## 3. Five-league fixture and source coverage

| League | Fixture inventory | Strict ESPN joins | Detailed-stat rows | Detailed-stat coverage of league inventory |
|---|---:|---:|---:|---:|
| Premier League | 380 | 27 | 140 | 36.8% |
| La Liga | 380 | 19 | 151 | 39.7% |
| Bundesliga | 306 | 17 | 108 | 35.3% |
| Serie A | 380 | 19 | 140 | 36.8% |
| Ligue 1 | 306 | 8 | 117 | 38.2% |
| **Total** | **1,752** | **90** | **656** | — |

The strict 90/90 Open-Matchday↔ESPN joins preserve league, home/away direction, source-specific team identity and kickoff-time tolerance (maximum 15 minutes); both source snapshots were fresh at the recorded execution. They are fixture identity/kickoff joins, **not independent score verification**.

The remaining **1,662 fixtures are outside the persisted ESPN 15-day comparison window**. They must not be described as failed or unmatched joins.

Latest normalized snapshot and import evidence:
- 1,752 fixtures.
- 12,440 normalized observations.
- 0 orphan observations.
- 0 missing/invalid observation timestamps.
- 165 source-quality groups.
- Temporary CI SQLite import: 1,752 fixtures, 12,440 observations, 661 result rows and 1,312 team-stat rows; 0 provenance skips, 0 unmapped leagues, integrity `ok`, foreign-key check clean.

The detailed-stat percentages above use all league fixtures as denominator. The separate 98.69–100% row-completeness metric refers only to rows that exist and is not whole-league coverage.

## 4. Alias inventory and reconciliation

Roster crosswalk coverage in `team_alias_registry_v64.json`:

| League | OpenFootball | Open-Matchday | ESPN observed roster |
|---|---:|---:|---:|
| Premier League | 20/20 | 20/20 | 20/20 |
| La Liga | 20/20 | 20/20 | 20/20 |
| Bundesliga | 18/18 | 18/18 | 18/18 |
| Serie A | 20/20 | 20/20 | 20/20 |
| Ligue 1 | 18/18 | 18/18 | 16/18 |
| **Total** | **96/96** | **96/96** | **94/96** |

- Aliases are league- and source-specific. Arsenal/Arsenal FC, Manchester United FC/Man Utd and Nottingham Forest FC/Nott'm Forest are represented through explicit canonical IDs.
- Fuzzy matching is not used for automatic acceptance. Unknown names and ambiguous pairs remain unresolved.
- ESPN's persisted window did not observe AJ Auxerre or Toulouse FC; those two entries remain UNKNOWN/unobserved, not guessed.
- OpenFootball's 96/96 is identity-roster coverage only. Its five 2026/27 source files share upstream commit `e6744429ee395bc86f247348c6184bb08d4eb361`, dated 2026-09-22, and are stale against the 72-hour freshness gate.

### Unmatched records and score conflicts

- In the current ESPN comparison window: 90 strict joins, all 90 matched; no unmatched/ambiguous/kickoff-conflict records were reported in that comparison set.
- Outside that window: 1,662 fixtures; status is OUTSIDE_COMPARISON_WINDOW, not NO_MATCH.
- OpenFootball fixture reconciliation: NOT_RUN because no fresh eligible OpenFootball snapshot manifest is present.
- Score conflicts: **NOT_EVALUATED / null**. This is deliberately not reported as zero.
- OpenFootball unmatched and ambiguous counts: **NOT_EVALUATED / null** for the same reason.

## 5. Implemented engineering changes

The branch contains the following implementation and regression work:

1. **Canonical match identity:** deterministic SHA-256 match IDs built from league, season, UTC-normalized kickoff and ordered home/away canonical team IDs. Equivalent timezone offsets normalize identically; reversed home/away order changes the ID; naive kickoff and same-team fixtures are rejected.
2. **Alias and fixture reconciliation:** explicit source/league crosswalk, freshness checks, direction-preserving identity and kickoff-delta checks. No fuzzy auto-acceptance or silent canonical overwrite.
3. **Data quality:** fail-closed fixture/observation validators; timezone and temporal-leakage checks; missing values remain NULL/UNKNOWN and are not eligible for model use.
4. **Database:** additive SQLite migrations for core entities, team/player/referee statistics, source record IDs/URLs, provenance, license/validation states and UTC timestamp guards.
5. **Database integrity:** primary/foreign keys, uniqueness constraints, append-only prediction/lock/audit controls, migration tracking and checksum protection. UTC guards cover fixtures, snapshots, observations, results, xG, odds, team statistics, player statistics, referees, lineups and player availability. Provider-native source record IDs are kept separate from generated internal row IDs.
6. **Backup/restore:** SQLite online backup, integrity verification, SHA-256, temporary-file restore and corrupt-backup rejection helpers.
7. **Regression automation:** canonical-ID, alias, reconciliation, database, backup/restore and data-quality tests are included in GitHub Actions.

The existing collectors and research engine were retained; this work does not certify every collector as a complete or licensed production feed.

## 6. CI and test evidence

Latest verified PR-head checks on `cb02b50506d88fc6149d8eeeb1e857a7b7ea8e5b`:

- [Python regression tests — run 49043065457](https://github.com/ufukblt/Futbol/actions/runs/49041533974): **177 tests passed**.
- [Source collector tests — run 49043069502](https://github.com/ufukblt/Futbol/actions/runs/49041533966): **31 tests passed**.
- An earlier strict normalized-snapshot/import integration run, [run 49043065457](https://github.com/ufukblt/Futbol/actions/runs/49041397884), passed its then-current 167-test suite and verified the 1,752-fixture/12,440-observation temporary SQLite import.

These are automated tests and fixture-based/integration checks. They do not prove current provider availability, data rights, forecast accuracy or profitability.

## 7. Remaining blockers before Phase 1 can close

| Blocker | Current state | Required evidence to close |
|---|---|---|
| OpenFootball third-source reconciliation | BLOCKED / NOT_RUN | Fresh, timezone-aware eligible snapshot and exact score/fixture comparison |
| ESPN roster completeness | PARTIAL | Authoritative source evidence for AJ Auxerre and Toulouse FC |
| Commercial data rights | OPEN | Written permission or suitable licenses for each intended use |
| Current xG/xGA | UNKNOWN | Timestamped, pre-kickoff observations with verified license and coverage |
| Lineups and player availability | UNKNOWN | Timestamped, source-backed confirmed/probable lineups and availability |
| Odds and odds movement | UNKNOWN | Lawful, timestamped five-league feed; no EV claims without odds |
| Referee assignments/cards | UNVERIFIED | Match-level source joins and historical coverage |
| Persistent production database | NOT_DEPLOYED | Deployment, access controls, scheduled backups and restore rehearsal |
| V26 model parity | NOT_VERIFIED | Controlled comparison against the canonical workbook/model |
| Prospective prediction locks | 0 verified in prior gate | At least 100 genuine pre-kickoff locks, at least 20 per league and 3 chronological windows |



### Superseding Phase 1 evidence — 2026-12-13

- Current verified V64 PR head: `cb02b50506d88fc6149d8eeeb1e857a7b7ea8e5b`.
- Python regression + strict snapshot QA: [run 49043065457](https://github.com/ufukblt/Futbol/actions/runs/49043065457), **177 tests passed**.
- Source collector regression: [run 49043069502](https://github.com/ufukblt/Futbol/actions/runs/49043069502), **31 tests passed**.
- Temporary SQLite import: 1,752 fixtures; 12,440/12,440 observations; 661 match results; 1,312 team-stat rows; 0 provenance skips; 0 unmapped leagues; integrity OK; foreign-key check clean.
- Migration sequence now includes 006 relational-integrity guards, 007 internal row identity and 008 UTC guards for player/referee/lineup/availability evidence.
- Last-5/last-10 and venue-specific goal-history windows preserve incomplete history as unavailable rather than filling it.
- Premature Phase 2-only files/workflow were removed from this branch to respect the requested phase boundary. PR #3 remains draft/unmerged.

## 8. Final acceptance decision

**Completed with evidence:** 529-match archive integrity check; five-league fixture inventory; alias roster audit; 90 strict Open-Matchday↔ESPN fixture identity joins; canonical match-ID helper; fail-closed data-quality checks; additive database schema and temporary full-snapshot import; backup/restore helpers; CI regression coverage.

**Not completed:** three-source score reconciliation, score-conflict count, all-season ESPN joins, current xG/lineup/availability/odds/referee feeds, license clearance, persistent production database, production restore drill, V26 parity and prospective lock acceptance gates.

**Final status: PHASE 1 PARTIAL / HOLD.** Do not start Phase 2, do not merge PR #3, do not change model coefficients and do not claim production readiness. Continue only with the Phase 1 blockers above.


## Superseding latest Phase 1 validation — 2026-12-13 00:05 UTC

- Verified code head: `e8df2cabdd51fcd9e736da2be4e6ed559b7d1089`.
- Python regression + strict snapshot QA: [run 49043648607](https://github.com/ufukblt/Futbol/actions/runs/49043648607), **180 tests passed**.
- Source collector regression: [run 49043648648](https://github.com/ufukblt/Futbol/actions/runs/49043648648), **31 tests passed**.
- Strict Open-Matchday ↔ ESPN reconciliation: 72 Open-Matchday fixtures in the current horizon; **69 MATCHED**, **3 OUTSIDE_ESPN_EVENT_WINDOW**, 0 true team-pair mismatches, 0 ambiguous, 0 kickoff conflicts. Per-league matches: PL 23, La Liga 15, Bundesliga 12, Serie A 16, Ligue 1 3.
- The three 27 December fixtures are outside the ESPN event window ending 26 December, not alias failures.
- Strict adapter: 1,752 fixtures, **12,398 observations**, 0 orphan rows, 0 invalid/missing timestamps, 165 source-quality groups.
- Temporary SQLite import: 1,752 fixtures; 12,398 observations; 661 results; 1,312 team-stat rows; 0 provenance skips; 0 unmapped leagues; integrity OK; FK check clean.
- OpenFootball score comparison remains NOT_EVALUATED/null because no fresh eligible OpenFootball snapshot exists.
- The Phase 1 CI scope guard rejects reintroduced Phase 2-only adapters, pipelines, test module and workflow; the final branch tree was cleaned of those artifacts.
