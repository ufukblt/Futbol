# V48 — Source integration completion boundary

Updated: 2026-12-12

## Delivered in repository
- Existing keyless Open-Matchday + ESPN collection and reconciliation remain separate from forecasting.
- Normalized five-league match/observation tables and expected-field coverage/freshness reporting remain active.
- Added blank, schema-specific templates for manual lineup and availability evidence.
- Added a runbook covering secret handling, provider request budgets, exact-only ID matching, raw-data storage/licensing, manual evidence validation and model promotion gates.
- No API keys or personal credentials were added to the repository.
- No canonical workbook or historical forecast was changed.

## Not honestly markable as complete
- PitchAPI live xG/xGA, shot-level metrics and predicted/confirmed lineup coverage: not live-verified; requires an account key and representative five-league responses.
- StrikerAPI live odds, movement, lineup and squad-availability coverage: not live-verified; requires an account key, exact schedule crosswalk and provider response validation.
- Injury/suspension and probable lineup manual evidence: no source records supplied.
- Public persistence/redistribution of provider raw responses: not approved. Repository is public; do not publish provider payloads or artifacts until terms permit it.
- Score probability calibration: not validated on a sufficiently powered, untouched chronological holdout. Historical score hit rates are not calibration.
- Prospective forecast-lock acceptance: the 529-match canonical workbook is not installed in the public Actions runner; there is no verified run of 100 or more pre-kickoff locks with subsequent audit.
- Model status remains HOLD / research-validation. Form, xG and Harman50 remain separate.

## Acceptance tests still required
1. Five-league PitchAPI live sample with nonzero xG coverage and correct null/error semantics.
2. Five-league StrikerAPI exact crosswalk with odds capture timestamps and a separately verified movement series.
3. Source-level lineup evidence with predicted/confirmed status retained.
4. Injury/suspension evidence with source URLs and timestamps; squad absence never becomes injury.
5. Field coverage/freshness and disagreement reports with zero orphan IDs and explicit ambiguity counts.
6. Calibration/reliability evaluation on a chronological holdout not used for model tuning.
7. At least 100 prospective immutable pre-kickoff locks, then independent post-match audits.
8. No regression to canonical 529-match workbook parity.

See `SOURCE_CONNECTION_RUNBOOK.md` for account-owner setup and exact execution boundaries.
