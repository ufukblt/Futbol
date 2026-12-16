# V170 — Phase 1 source-rights and immutable-lock audit

Date: 2026-12-17  
Repository: `ufukblt/Futbol`  
Status: Phase 1 remains HOLD. Phase 2 remains closed.

## 1. Existing lock population

Supabase table `football_forecast_locks` contains 399 immutable lock records:
- 390 Form-only locks.
- 9 PitchAPI-derived full-model locks.
- 399/399 unique forecast IDs.
- 399/399 record SHA-256 values have valid 64-character format.
- 399/399 satisfy `input_cutoff_utc <= locked_at_utc < kickoff_utc`.
- 390/390 Form-only locks have Open-Matchday and ESPN source timestamps embedded in their snapshot IDs at or before the input cutoff.
- The 9 PitchAPI-derived locks do not have independently parseable source retrieval timestamps in their snapshot identifiers.

The raw Open-Matchday and ESPN source payloads were not retained after the original runner completed. Their hashes and timestamps remain in lock metadata and workflow logs, but the raw payload content cannot now be independently re-hashed. This is a provenance limitation; no historical lock was edited or deleted.

## 2. Rights classification

An append-only table, `forecast_lock_rights_audits`, was created and populated for every source identifier attached to the 399 existing locks.

| Source classification | Snapshot audit rows | Affected locks | Decision |
|---|---:|---:|---|
| Open-Matchday non-commercial | 390 | 390 | Personal/non-commercial research only; not for a commercial product |
| ESPN public endpoint, rights unverified | 390 | 390 | Exclude from commercial feature/lock provenance until rights are clarified |
| Fixture reconciliation derived from uncleared sources | 399 | 399 | Not independently rights-cleared |
| Canonical private workbook, row-level provenance unknown | 390 | 390 | Preserve; do not assume external data rights |
| PitchAPI internal-only / betting integration clarification pending | 45 | 9 | Private research only; not commercial production |

The table is append-only with an immutable update/delete trigger. It annotates historical records without mutating the original locks.

**Commercial-use result:** zero of the existing 399 locks currently qualify as fully rights-cleared commercial locks. This does not prohibit personal non-commercial research where the relevant source terms permit it.

## 3. New-lock safeguard

The legacy `create_prospective_locks.py` route depended on Open-Matchday and ESPN. It now returns `HELD` and creates no new locks. The daily workflow only syncs records listed in the current run's `created_records`; it no longer re-ingests all recently dated historical locks on every run.

A replacement rights-cleared route is selected:
- OpenFootball CC0 for historical results.
- StrikerAPI `list_games` for current-season results and fixtures, with immutable private payload snapshots.
- StrikerAPI terms permit storage, own-model training and derived commercial outputs while the account remains open; raw data redistribution remains prohibited.
- ESPN and Open-Matchday are not inputs to the replacement lock route.

StrikerAPI's current observed credit balance is below the 300-credit reserve. No further paid provider calls will be made until the balance is restored. The per-game PIT shot-map workflow is manual-only, capped at 200 credits, reserves 300 credits and excludes game IDs already stored in private Supabase.

## 4. Historical validation progress

### Bundesliga result reconciliation
- OpenLigaDB API returned 306 rows; 117 were marked finished.
- 80 exact fixture/date/score rows independently matched ESPN.
- 37 rows remain unresolved; no score conflicts were accepted.
- 20 verified results missing from the canonical workbook were appended only to a temporary runner-local QA copy.
- Canonical workbook SHA-256 was unchanged; all added xG fields remain null.
- The QA copy's Bundesliga date-cluster partition meets the 20-match minimum in all three windows without splitting same-day clusters.

OpenLigaDB is ODbL 1.0 and permits commercial use with attribution/share-alike. ESPN was used only as a QA cross-check in this run, not as the result source for the temporary supplement. The 20 rows are not written into the canonical workbook.

### XGMind 2025/26 static prior
- 1,750 2025/26 XGMind rows retained across all five leagues.
- Exact source-name aliases for returning clubs were added only to the temporary QA copy; promoted clubs without 2025/26 top-flight history remain missing.
- Current-season XGMind xG values were cleared and never used.
- Three chronological, date-cluster-preserving windows now meet the 20-match minimum for Form, XG and Harman in every league.

Window match counts:

| Window | Form: PL / LL / BL / SA / L1 | XG and Harman: PL / LL / BL / SA / L1 |
|---|---|---|
| 1 | 33 / 38 / 34 / 37 / 30 | 30 / 34 / 30 / 32 / 28 |
| 2 | 34 / 37 / 30 / 35 / 29 | 23 / 25 / 20 / 25 / 23 |
| 3 | 32 / 41 / 35 / 34 / 31 | 24 / 30 / 26 / 25 / 25 |

Overall retrospective diagnostics on the 2026/27 target cohort:
- Form: 510 matches; log loss 1.1781; Brier 0.6962.
- XG: 400 matches; log loss 1.0850; Brier 0.6551.
- Harman 50/50: 400 matches; log loss 1.0738; Brier 0.6482.

Paired date-cluster bootstrap on the 400 common XG/Harman matches:
- XG vs Form log-loss CI: [-0.2475, 0.0220] — crosses zero; no clear improvement.
- Harman vs Form log-loss CI: [-0.1983, -0.0352] — favors Harman.
- Harman vs Form Brier CI: [-0.0729, -0.0060] — favors Harman.
- Harman vs Form top-3 score hit CI: [0.0051, 0.0929] — favors Harman.
- Exact-score CI crosses zero.

These are retrospective research diagnostics only. XGMind's dataset-level CC BY 4.0 claim is recorded, but upstream provider provenance remains unverified. No model is promoted and no coefficients are changed.

## 5. Remaining Phase 1 gates

1. Persist and independently re-hash source snapshots for every new lock; no ephemeral-only evidence.
2. Build the replacement StrikerAPI + OpenFootball CC0 Form-only lock path.
3. Create at least 100 new rights-cleared, immutable prospective locks across the five leagues; verify source snapshot timestamps, content hashes and kickoff ordering.
4. Confirm canonical workbook row-level source provenance before using it as a production feature source.
5. Resolve XGMind upstream provenance in writing before production model activation.
6. Complete PIT xG collection and validation; do not infer missing xG, injuries, confirmed lineups or probable XIs.
7. Preserve separate Form, XG and Harman models; no blending or coefficient changes without new walk-forward tests.

No historical lock, audit row, canonical workbook row, model coefficient or prior prediction was altered.
