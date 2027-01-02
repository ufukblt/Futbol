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


## Additional current evidence discovered in the daily main-branch workflow

Main-branch daily snapshot run [53211802373](https://github.com/ufukblt/Futbol/actions/runs/53211802373) executed `research_validation.py` against the private canonical workbook on 2027-01-02 (Istanbul 01:50 approx). This is newer evidence than the older V70/V71 summaries and must be retained separately from the V78 branch test.

Overall 385-match results:
| Metric | Form | xG | Harman50 |
|---|---:|---:|---:|
| 1X2 log loss | 1.201163 | 1.095317 | 1.104046 |
| Brier | 0.694991 | 0.660254 | 0.660143 |
| 1X2 accuracy | 47.27% | 44.68% | 48.05% |
| Exact score | 8.57% | 7.79% | 7.27% |
| Top-3 exact | 24.42% | 25.97% | 26.75% |
| Within one goal | 49.09% | 56.36% | 55.32% |

Date-cluster bootstrap comparisons:
- xG minus Form log-loss 95% CI: [-0.246861, 0.001894] — crosses zero.
- Harman50 minus Form log-loss 95% CI: [-0.181938, -0.039318] — entirely below zero, favouring Harman50 for this metric.
- The reported Brier, exact-hit and Top-3 paired intervals cross zero; no clear paired evidence on those metrics.

Critical partition issue:
- Three windows were attempted, but Bundesliga had 0 scored rows in each window.
- Bundesliga has 61 matches across 20 distinct dates in this dataset. The no-same-day-split constraint's best unconstrained partition was 18 / 19 / 24, below the configured minimum of 20 in every window.
- The overall 385-match results therefore cannot be treated as a five-league complete three-window acceptance.
- The same report's decision was HOLD.

Missing requested metrics remain: Top-5 exact score, scoreline negative log likelihood, goal MAE, calibration error and complete per-league comparisons. This is useful research evidence, not permission to change model coefficients or promote a model.
