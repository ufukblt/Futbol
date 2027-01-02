# V78 Phase 3 Model Validation Report — Baseline

Date: 2027-01-02 (Europe/Istanbul, UTC+3)
Status: NOT_ACCEPTED

## Existing model implementation
`offline_model_engine.py` implements separate Form, xG and Harman50 tracks with Poisson score grids. Its documentation says it reproduces three v1 walk-forward models on a 385-match sample to four-decimal parity for log loss, Brier and 1X2 accuracy. It explicitly does not implement separate ridge team-strength, Dixon-Coles, time-decay or other research candidates.

## Existing reported baseline
V70 reports a prior Form-only baseline of 21,589 historical match rows, 21,042 scored, three chronological windows; log loss 1.194316, Brier 0.703203, 1X2 accuracy 44.27%, exact score 8.85%, Top-3 exact 24.47%, within-one-goal 51.33%. This is a prior report, not a fresh V78 run and not a complete Form/xG/Harman comparison.

V71 explicitly states that no new valid independent comparison was produced and that requested Top-5, scoreline NLL, goal MAE, calibration error, full league splits and bootstrap intervals were not run in that version.

## Required validation
- Execute identical chronological windows on independently eligible datasets.
- Compare Form, xG and Harman only on matched eligible fixture cohorts, while retaining provider separation.
- Report exact, Top-3, Top-5, within-one-goal, scoreline NLL, Brier, 1X2 log loss/accuracy, goal MAE and calibration error.
- Report per-league sample sizes and paired date-cluster bootstrap confidence intervals.
- Add Dixon-Coles/Bivariate Poisson only as separate research candidates with tests and no coefficient promotion until evidence supports it.
- Prevent all post-kickoff leakage and preserve locked predictions.

No coefficients were changed. Phase 3 is not accepted.
