# Canonical workbook audit — 2026-12-09

## Scope
Inspected the materialized canonical workbook `2026_27_Futbol_Model_Merkezi_v11_ZAMAN_DUYARLI_TAKIM_GUCU.xlsx` directly. The `Mac_Duzeyi` sheet contains 529 matches, 14 columns, date range 2026-08-15 through 2026-11-21. Both home and away xG fields are populated for all 529 rows. Shot and event-stat coverage is lower and varies by league (approximately 92.05%–96.49% for shots / shots on target / fouls / cards; corners approximately 93.18%–96.77%).

## Correct model evaluation figures from workbook
The workbook's `WalkForward_Backtest` has 385 matches per model (1,155 model-match rows). Recalculated means directly from that sheet:
| Model | Matches | Log loss | Brier | 1X2 accuracy |
|---|---:|---:|---:|---:|
| Form | 385 | 1.2012 | 0.6950 | 47.27% |
| Harman50 | 385 | 1.1040 | 0.6601 | 48.05% |
| xG | 385 | 1.0953 | 0.6603 | 44.68% |

The workbook's `Zaman_Duyarli_Kontrol` sheet reports 212 chronological training matches and 91 holdout matches. Holdout unweighted reference: log loss 0.904999, Brier 0.529587, 1X2 accuracy 62.64%, exact score 13.19%, within-one-goal 76.92%. 120-day decay does not improve holdout 1X2/log loss/Brier and remains research-only.

The workbook's `Takim_Gucu_Kontrol` reports on the 91-match holdout that ridge-like team-strength reg=2 yields log loss 0.904994, Brier 0.529584, 1X2 accuracy 62.64%, exact score 13.19%, within-one-goal 76.92%, versus venue-xG reference log loss 0.950857, Brier 0.562068, 1X2 accuracy 60.44%. This is a small single holdout and is not sufficient for promotion.

The workbook's `Dixon_Coles_Kontrol` reports rho=0.025 selected on the first 212 training matches; on 91 holdout matches log loss improves only from 0.953869 to 0.952642 and Brier from 0.564094 to 0.563227, with unchanged 1X2 accuracy 60.44%. It remains a research candidate, not default.

The workbook's `Agirlik_Optimizasyon_Test` reports a 29% Form / 71% xG blend chosen on 269 matches and evaluated on 116 holdout matches: log loss 1.00585, Brier 0.60156, 1X2 accuracy 53.45%, compared with Harman50 50.00% accuracy. The workbook explicitly says this is only a blend over recorded probabilities and not a newly trained feature-level model; do not promote based on this one window.

## Critical mismatch found in the new repository engine
`offline_model_engine.py` is a simplified v1 reproduction using the last five matches from `Mac_Duzeyi`, all venues, and league-level baselines. It is NOT the canonical workbook's full model suite: it does not reproduce the venue-aware xG model, team-strength regularization, Dixon-Coles candidate, calibration sheets, or the full feature/identity handling in the workbook. Its backtest coverage also differs from the workbook's stored 385-match walk-forward sample. It must be labelled a prototype and must not replace or claim to reproduce the canonical workbook.
The initial 367-versus-385 coverage discrepancy was traced to team-name aliases, not to same-day leakage or missing match history. The workbook's `Takim_Adi_Denetimi` sheet maps source-specific names to stable team keys (for example, Paderborn / SC Paderborn 07, Lens / RC Lens, and Bournemouth / AFC Bournemouth). Recounting eligibility from `Mac_Duzeyi` after applying these league-scoped keys yields all 385 fixtures with at least three strictly earlier matches for both teams. The repository engine now loads and applies this alias map; a regression test covers alias-based history lookup. A second edge case was found: zero expected goals are valid Poisson inputs and must not cause a forecast to be dropped. The engine now accepts zero lambdas, with a regression test. After these corrections, the simplified replay covers 385 matches per model, matching the canonical sample size.
The prediction-level mismatch was then traced to the exact scaling and clipping rules. The canonical formulas are: home lambda = home team's last-five attack average × away team's last-five goals-conceded average ÷ prior league home average; away lambda = away team's last-five attack average × home team's last-five goals-conceded average ÷ prior league away average. Both lambdas are clipped to [0.15, 4.0]. With league-scoped team aliases, strict prior-day history, these formulas, and the same 0–10 normalized independent-Poisson grid, an independent replay reproduces the canonical metrics to four decimal places:
| Model | Replayed log loss | Replayed Brier | Replayed 1X2 accuracy |
|---|---:|---:|---:|
| Form | 1.2012 | 0.6950 | 47.27% |
| Harman50 | 1.1040 | 0.6601 | 48.05% |
| xG | 1.0953 | 0.6603 | 44.68% |
This is now a matching historical reproduction on the 385-match sample, not evidence of prospective skill. The repository engine has been updated with the formula, alias map, and [0.15, 4.0] clipping bounds. Production promotion still requires untouched prospective locks and broader chronological windows.
A first local attempt to recompute Harman50 accidentally averaged the modal score pair rather than expected-goal lambdas; that exploratory calculation is discarded and must not be used. The current prototype correctly averages Form and xG expected-goal lambdas, but remains a simplified implementation and is not a canonical reproduction.

## Operational data limitations
Workbook API sheets (`API_Fikstur`, `API_Sakatliklar`, `API_Oranlar`, `API_Ilk11`) are empty templates. No verified live fixture, injury, odds or lineup feed is stored in this workbook. The daily snapshot collector has previously failed Actions runs; it is not certified operational. The offline QA workflow tests code behavior, not data freshness, model skill, or prospective forecast quality. After correcting team alias handling and the test expectation, the latest offline QA run (2026-12-09, run 48339405841) passed all 11 unit tests.

## Required corrective actions (do not promote yet)
1. Keep the canonical workbook immutable; treat it as the current source of truth.
2. Build a canonical adapter that reads the workbook's existing model output sheets and methods, rather than silently substituting the simplified v1 prototype.
3. Reconcile the 18 final-day walk-forward rows and confirm no same-day leakage or hidden data dependencies.
4. Add per-model exact-score/top-3 scoring and calibration metrics to the common chronological holdout.
5. Evaluate team-strength reg=2, Dixon-Coles rho=0.025 and 29/71 blend on multiple untouched chronological windows before promotion.
6. Implement source-timestamped live data collection; separate fixture, xG, lineups/injuries, odds and referee/card availability. Missing fields remain missing.
7. Do not issue a high-confidence forecast when team mapping, history coverage, or critical lineup data is unresolved.
8. Lock forecasts before kickoff and audit outcomes separately.

## Release decision
HOLD. Code tests passing is not model validation. No model promotion, no claim of a complete end-to-end pipeline, and no forecast based on unverified live inputs.
