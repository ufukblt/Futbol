# V65 — XGMind independent scorecard

## Purpose
Measure the XG-only track independently against verified real match outcomes. This evaluator is read-only: it never edits forecast locks or audit records and does not retrain or recalibrate the model.

## Eligible population
A match is scored only when all conditions pass:
1. The forecast is an immutable forecast_locks JSON record.
2. The lock hash verifies and forecast creation, input cutoff, lock time, and kickoff establish a genuine pre-kickoff record.
3. predictions.xg is present with valid positive lambdas, a complete top-three score list, and normalized 1X2 probabilities.
4. A post-match audit exists, its own hash verifies, its locked-record hash matches the lock, its event ID matches the locked event ID, and it has a non-empty result source.
5. The audit timestamp is not earlier than kickoff.

Draft/unlocked V64 rows, historical retrospective predictions, missing results, and unavailable xG tracks are excluded. They are never treated as misses and never silently counted as valid forecasts.

## Metrics
- Score NLL: negative log probability of the actual score under independent Poisson lambdas, using full support (not a truncated score grid).
- Exact Top-1: percentage where the highest-probability predicted score equals the final score.
- Top-3 coverage: percentage where the final score is among the three listed score outcomes.
- 1X2 log loss and multiclass Brier sum: calculated from the frozen 1X2 probabilities.
- Home/away goal MAE: absolute error between each lambda and the corresponding final goals; mean team-goal MAE is their combined mean.

Lower is better for NLL, log loss, Brier and MAE. Higher is better for exact Top-1 and Top-3.

## Uncertainty
A deterministic date-cluster bootstrap resamples match dates, not individual matches, and reports 95% percentile intervals. Fewer than two independent dates yields no interval. This is uncertainty around the observed scorecard, not proof of future profitability or model superiority.

## Outputs
- xgmind_scorecard/latest_scorecard.json: overall and per-league scorecard, exclusions, date-cluster intervals.
- xgmind_scorecard/match_level_scores.csv: auditable match-level metrics.
- xgmind_scorecard/excluded_records.json: every rejected record and reason.

## Run
python evaluate_xgmind_scorecard.py
python -m unittest -v test_xgmind_scorecard.py

The scorecard must be interpreted alongside sample size, number of independent match dates, data-source freshness, and prospective lock coverage. It does not authorize model promotion. Keep XG Mind separate from Form and Harman50 until multiple untouched prospective windows support a promotion decision.
