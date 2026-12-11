# Canonical workbook recovery and preflight — 2026-12-11

## Correction to the earlier gap register

The exact canonical workbook was present as an automatically mounted conversation/library file and is now directly accessible in the working runtime:
`/mnt/data/files/2026_27_Futbol_Model_Merkezi_v11_ZAMAN_DUYARLI_TAKIM_GUCU.xlsx`.

Earlier wording that the canonical workbook was not found / unavailable was incorrect. The previous search and mount path did not expose it at that point. This document supersedes that blocker statement.

## Verified identity and schema

- SHA-256: `20d12d701f64a0117461baedb4227410a090c152de518a07169cceed56e936d2`
- Matches the archived expected SHA-256 exactly.
- Required sheet: `Mac_Duzeyi` — present.
- Rows: 529 data rows (530 including header).
- Required fields: Lig, Tarih, Ev Sahibi, Deplasman, Ev Gol, Dep Gol, Ev xG, Dep xG — all present, zero nulls.
- Duplicate keys on (Lig, Tarih, Ev Sahibi, Deplasman): 0.
- Negative xG values: 0.
- Date coverage: 2026-08-15 through 2026-11-21.
- League rows: La Liga 124; Serie A 114; Premier League 107; Ligue 1 96; Bundesliga 88.

Preflight result: PASS for file identity, required sheet/schema, row count, required-field completeness, duplicate key check, and nonnegative xG.

## Important coverage caveat — 529 does not mean full league coverage

The workbook's `Genel_Durum` sheet shows target-team coverage in the 22 November fixture scope:
- Premier League: 4 target teams / 4 with 10-match form.
- La Liga: 8 / 8.
- Serie A: 10 / 10.
- Bundesliga: 4 / 4 target teams, but 0 with 10-match form records.
- Ligue 1: 6 / 6.

This is a selected-team/match dataset, not a complete all-team, all-fixture league database. Bundesliga last-10 form coverage is explicitly 0/4. Do not generalize 529 rows into complete five-league coverage.

## Verified field coverage

Across the 1,058 team-match rows:
- Goals for and against: 100% complete.
- Team xG and opponent xG: 100% complete in this workbook.
- Shots, shots on target, fouls, cards and corners: between 92.05% and 96.77% by league, not complete.
- Big Chances: no verified field in the core match table; remain NOT_AVAILABLE.
- API_Fikstur, API_Sakatliklar, API_Oranlar, API_Ilk11 sheets contain headers only. API_Durum states API key not entered and request skipped. Therefore no actual injury, lineup, odds or API fixture enrichment is present in this workbook.

## Existing model warnings to preserve

- Time-weighting notes say equal weights were best for 1X2 in the recorded control period; 120-day half-life retained only as a score-research challenger.
- Score calibration parameter 1.075 failed the control period and was not promoted.
- Dixon-Coles is not promoted based on prior control evidence.
- Keep Form, xG, Harman50 as separate arms; evaluate by target metric.
- Historical walk-forward results are not immutable real-time forecast locks.

## Next actions

1. Use this verified canonical workbook as the private local source for preflight and offline QA; never upload it into the public GitHub repo.
2. Run the actual repository preflight and test suite in CI with the private workbook supplied as an encrypted workflow artifact/secret-backed download or a private runner mount. A public workflow without the workbook must explicitly mark locking skipped.
3. Repair team-history coverage, starting with Bundesliga 0/4 last-10 coverage and selected-team scope in all leagues.
4. Add independent xG challenger snapshots with retrieval timestamp, provider ID, mapping QA and license notes.
5. Keep API-dependent lineup/injury/odds fields unavailable until an authorized API key exists; never infer them.
6. Do not generate production locks until the workbook, fixture snapshot, model run, and lock anchor are all verified.

## Current status

Canonical workbook identity/schema preflight: PASS.
Full five-league team coverage: FAIL / PARTIAL.
API enrichment: BLOCKED_NO_KEY.
Prospective immutable real forecast locks: not yet demonstrated.
Production release: HOLD.
