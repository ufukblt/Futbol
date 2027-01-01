# V67 — Model/backtest gap report

**Status: HOLD**

Retained V66 Form-only baseline:
- 21,589 historical rows; 21,042 scored after strict-prior-history warm-up.
- Three chronological windows.
- Log loss 1.194316; Brier 0.703203; 1X2 accuracy 44.27%.
- Exact score 8.85%; Top-3 exact score 24.47%; within-one-goal 51.33%.

Not evidenced as completed:
- Common-sample, five-league Form vs xG vs Harman comparison.
- Independent xG-only and Harman-only walk-forward evaluations.
- Comparable Poisson / Dixon-Coles / Bivariate Poisson evaluation.
- Bootstrap confidence intervals and complete league-specific calibration.
- Verified pre-kickoff feature history for every source and every test row.

No coefficients changed and no post-kickoff data was added. The existing Form-only result must not be described as a complete model comparison. Missing fields remain missing; no synthetic data was introduced.