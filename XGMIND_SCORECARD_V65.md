# V65 — XGMind independent scorecard

## Purpose
Measure the XG-only track independently against verified real match outcomes. The evaluator is read-only and never edits forecast locks or audit records.

## Eligible population
Only integrity-verified, immutable, genuine pre-kickoff locks with a matching post-kickoff result audit are scored. XGMind model version is required; Form/Harman50 and the canonical xG model cannot enter this scorecard. Draft/unlocked rows, missing results, stale/invalid timestamps, duplicate fixtures, and hash failures are excluded with reasons.

The importer reads the V64 Bootstrap_137 sheet, requires exact league + home team + away team + UTC kickoff agreement with the two-source ESPN/Open-Matchday reconciliation, and locks only fixtures at least ten minutes before kickoff. It records the source/workbook hashes and labels xG freshness separately. A stale-source lock is a diagnostic cohort, not production approval.

## Metrics
- Score NLL: negative log probability of the actual score under independent Poisson lambdas, using full support.
- Exact Top-1 and Top-3 score coverage.
- 1X2 log loss and multiclass Brier sum from frozen probabilities.
- Home/away goal MAE and mean team-goal MAE.

Lower is better for NLL, log loss, Brier and MAE. Higher is better for exact Top-1 and Top-3.

## Uncertainty
A deterministic date-cluster bootstrap resamples match dates and reports 95% percentile intervals. Fewer than two independent dates yields no interval. Reports are split by league and xG freshness cohort (<=14 days versus >14 days).

## Outputs
- xgmind_scorecard/latest_scorecard.json: overall and per-league/freshness scorecard, exclusions, date-cluster intervals.
- xgmind_scorecard/match_level_scores.csv: auditable match-level metrics.
- xgmind_scorecard/excluded_records.json: rejected records and reasons.

## Run
python lock_xgmind_drafts.py --workbook data/V64_XGMIND_DRAFT_FORECASTS_2026-12-13.xlsx
python audit_completed_forecasts.py
python evaluate_xgmind_scorecard.py
python -m unittest -v test_xgmind_scorecard.py test_lock_xgmind_drafts.py

The scorecard does not authorize model promotion. Keep XGMind separate from Form and Harman50 until multiple untouched prospective windows support promotion.
