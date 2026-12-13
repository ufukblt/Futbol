# V64 Model Performance Report

## Existing eligible research evidence (not a prospective production claim)
The 2026-12-10 independent xG audit evaluated 356 retrospective walk-forward matches:
- Form: scoreline log loss 1.2138; Brier 0.7002; 1X2 accuracy 47.47%; exact score 7.87%; top-3 23.31%; within-one-goal 48.03%.
- Canonical xG: log loss 1.0967; Brier 0.6607; 1X2 accuracy 44.10%; exact score 7.30%; top-3 25.28%; within-one-goal 56.18%.
- 11footy xG: log loss 1.0986; Brier 0.6575; 1X2 accuracy 45.51%; exact score 8.15%; top-3 26.40%; within-one-goal 57.02%.
- Harman50 canonical: log loss 1.1103; Brier 0.6636; 1X2 accuracy 48.31%; exact score 7.02%; top-3 25.84%; within-one-goal 53.93%.
- Harman50 11footy: log loss 1.1220; Brier 0.6681; 1X2 accuracy 47.19%; exact score 7.30%; top-3 25.56%; within-one-goal 52.25%.

These are historical, single-season retrospective research figures. They do not establish three prospective windows, full league-by-league stability or production calibration. V64 adds a separate scoreline-distribution challenger implementing independent Poisson, Dixon-Coles and bivariate Poisson calculations. It is not promoted and no parameters are fitted. No baseline model weights were changed or promoted in V64.
