# V64 — Live public-source baseline audit

**Evidence date:** 2026-12-13 06:56 UTC  
**Workflow:** [Daily five-league free snapshot, run 49079193912](https://github.com/ufukblt/Futbol/actions/runs/49079193912)  
**Source commit checked out by that run:** `b2a1b817ae3e7a5e1a0edb3a54077f8d598f9661` (main; this is a baseline evidence run, not a live run of the V64 feature branch).

## 1. What the run actually fetched

- Open-Matchday: 15/15 CSV files fetched (fixtures/results/goals for five leagues).
- ESPN: 75/75 scoreboard requests fetched; 72 events returned across the 15-day window including current day.
- Current run reconciliation output: 72/72 rows labeled `MATCHED` by its older candidate method. Each record explicitly says it is a name/date candidate and requires further review; this is not the later strict 21-day reconciliation acceptance gate.
- Normalized inventory: 1,752 season fixtures; 11,090 observations; 0 orphan observation rows; 0 invalid/missing observation timestamps.
- The scheduled workflow completed and committed its snapshots to main. No xG model forecast was run from these source observations.

## 2. Result freshness — league by league

| League | Result rows in source CSV | Latest row date | Freshness vs 72h gate at 13 Dec 06:56 UTC |
|---|---:|---|---|
| Premier League | 140 | 2026-12-06 | STALE (~6 days) |
| La Liga | 153 | 2026-12-11 | FRESH (~42h) |
| Bundesliga | 109 | 2026-12-11 | FRESH (~42h) |
| Serie A | 141 | 2026-12-11 | FRESH (~42h) |
| Ligue 1 | 118 | 2026-12-11 | FRESH (~42h) |

File retrieval time is not a substitute for each league's latest actual result date. Premier League result history remains ineligible as a fresh current-form source until new results appear. The other four leagues pass this single latest-result age check, but this does not prove record-level point-in-time availability for historical backtests.

## 3. Completed-match statistics — observed coverage

The normalized quality report uses completed matches as the denominator. For the current fetched result rows, home/away goals were populated for 100% of rows in all five leagues. Home/away shots, shots on target, corners, yellow cards and red cards were populated for:

| League | Non-goal match-stat coverage |
|---|---:|
| Premier League | 100.00% (140/140) |
| La Liga | 98.69% (151/153) |
| Bundesliga | 99.08% (108/109) |
| Serie A | 99.29% (140/141) |
| Ligue 1 | 99.15% (117/118) |

These values describe fields already present in completed-result CSVs. They are not xG, are not a guarantee of the same coverage on every future fixture, and are not evidence that all source records were available before their historical kickoffs.

## 4. Fields still absent from actual source observations

The source-quality report contains explicit expected-field groups for PitchAPI, StrikerAPI and manual evidence. In all five leagues, observed count and populated-value count are **zero** for:

- xG and xGA (PitchAPI expected fields);
- shots and shots-on-target as separate PitchAPI observations; big chances;
- confirmed and probable lineups (PitchAPI);
- lineup and squad availability (StrikerAPI);
- bookmaker odds and odds movement (StrikerAPI);
- manually evidenced injuries and probable lineups.

These groups have `UNKNOWN` freshness and 0% coverage, not `FRESH`, not zero-valued match statistics and not proof that a player is available. No PitchAPI or StrikerAPI credentials were used in the scheduled public workflow.

## 5. Branch/version caveat

This scheduled run checked out main at `b2a1b817...`. The V64 remediation branch contains subsequent changes, including the ESPN fixture horizon correction to 21 days and a separate per-league latest-result freshness gate. This run is retained as a real public-source baseline, not represented as validation of those newer branch changes. The branch's manual live-source workflow has not been dispatched in this execution.

## 6. Decision

- Open-Matchday/ESPN can support a limited fixture/result and completed-match-statistics research layer, subject to source-specific rights and per-league freshness.
- Premier League latest results are stale in this snapshot and must be excluded from fresh form calculations.
- xG, lineup, injury/availability, odds and odds movement remain `NULL/UNKNOWN` in the actual observations; no substitution or inferred zero is allowed.
- Open-Matchday is non-commercial and upstream rights remain separate. ESPN has no blanket open-data license verified. This is not a commercial-production clearance.
- No provider is promoted, no predictions/weights changed, no Phase 2, no merge.

## Evidence links

- [Workflow run 49079193912](https://github.com/ufukblt/Futbol/actions/runs/49079193912)
- [Open-Matchday manifest at evidence commit](https://github.com/ufukblt/Futbol/blob/main/data_snapshots/latest.json)
- [ESPN manifest at evidence commit](https://github.com/ufukblt/Futbol/blob/main/espn_snapshots/latest.json)
- [Fixture reconciliation](https://github.com/ufukblt/Futbol/blob/main/reconciliation_reports/latest.json)
- [Field-level source quality report](https://github.com/ufukblt/Futbol/blob/main/normalized_data/source_quality_report.json)