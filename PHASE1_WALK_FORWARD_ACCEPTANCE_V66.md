# Phase 1 Walk-Forward Acceptance V66

## Verified historical baseline

The V65 OpenFootball report records a five-league historical Form-only cohort:
- 2014/15–2025/26.
- 60 pinned source files.
- 21,589 completed match rows.
- 21,042 Form-scored matches after strict-prior-history warm-up.
- Three chronological date-cluster windows for each league; same-day clusters not split.
- Overall Form-only retrospective metrics: log loss 1.194316; Brier 0.703203; 1X2 accuracy 44.27%; exact score 8.85%; Top-3 exact score 24.47%; within-one-goal 51.33%.

The PR-head workflow `52036683443` completed successfully. This supports the historical Form pipeline and its regression suite.

## Not accepted as complete

The required final acceptance is broader than the existing Form-only baseline. No complete same-match-set five-league comparison with three chronological windows, independent Form/xG/Harman tracks, calibrated Poisson/score-distribution benchmark, all requested metrics and bootstrap confidence intervals was evidenced in the audited files.

OpenPlay is historical static data with post-match scraped_at and unresolved upstream rights. XGMind lacks record-level observed/captured timestamps and upstream rights. BSD has unresolved match aggregate xG differences. PitchAPI remains internal-only pending rights clarification. These limitations prevent a full rights-cleared xG/Harman acceptance cohort.

## Required final tests

For each league and each eligible model track:
- Exact score accuracy.
- Top-3 and Top-5 score accuracy.
- Within-one-goal accuracy.
- Scoreline negative log likelihood.
- Brier score.
- 1X2 log loss and accuracy.
- Goal MAE.
- Calibration error.
- Bootstrap confidence intervals.
- Explicit sample size, excluded sample size and exclusion reasons.

No coefficient changes are authorized by this audit. Historical performance is not profitability evidence.

## Decision

Form-only historical chronology/data validation: PASS.
Full Phase 1 walk-forward acceptance: UNVERIFIED / BLOCKED by missing rights-cleared xG/Harman and common sample evidence.
