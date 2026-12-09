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

The workbook's `Zaman_Duyarli_Kontrol` sheet reports 212 chronological training matches and 91 holdout matches. Holdout unweighted reference: log loss 0.904999, Brier 0.529587, 1X2 accuracy 62.64%, exact score 13.19%, within-one-goal 76.92%. 120-day decay does not improve holdout 1X2/log loss/Brier and remains research-only. A data-integrity issue was also found in `Zaman_Duyarli_Tahminler`: row-level column labels and numeric values are shifted/misaligned, so its row-level decay predictions must not be used until repaired. The summary control sheet is retained as aggregate evidence only.

The workbook's `Takim_Gucu_Kontrol` reports on the 91-match holdout that ridge-like team-strength reg=2 yields log loss 0.904994, Brier 0.529584, 1X2 accuracy 62.64%, exact score 13.19%, within-one-goal 76.92%, versus venue-xG reference log loss 0.950857, Brier 0.562068, 1X2 accuracy 60.44%. A 303-match three-window comparison shows team strength better in two windows, but date-cluster 95% intervals cross zero for both log loss and Brier, and two of three windows fail the minimum per-league sample gate. It remains research-only.

The workbook's `Dixon_Coles_Kontrol` reports rho=0.025 selected on the first 212 training matches; on 91 holdout matches log loss improves only from 0.953869 to 0.952642 and Brier from 0.564094 to 0.563227, with unchanged 1X2 accuracy 60.44%. A further 303-match, three-window comparison against standard Poisson shows tiny differences; date-cluster 95% intervals cross zero for both log loss and Brier. It remains a research candidate, not default.

The workbook's `Agirlik_Optimizasyon_Test` reports a 29% Form / 71% xG blend chosen on 269 matches and evaluated on 116 holdout matches: log loss 1.00585, Brier 0.60156, 1X2 accuracy 53.45%, compared with Harman50 50.00% accuracy. The workbook explicitly says this is only a blend over recorded probabilities and not a newly trained feature-level model; do not promote based on this one window.

## Critical mismatch found in the new repository engine
`offline_model_engine.py` now reproduces the canonical workbook's core v1 Form, xG and Harman50 walk-forward calculations on the same 385-match sample, including team alias keys, prior-day-only history, last-five all-venue rates, venue-specific league scaling, lambda clipping [0.15, 4.0], and normalized independent Poisson 0–10. The independently recalculated log loss, Brier and 1X2 accuracy match the workbook to four decimal places (table above). This confirms historical implementation parity for the three core v1 models. It still does NOT implement the separate venue-aware xG model, team-strength regularization, Dixon-Coles candidate, time-decay variants, calibration/optimization experiments, or the full workbook reporting layer. Those remain separate research candidates and must not be conflated with the core v1 engine.
The initial 367-versus-385 coverage discrepancy was traced to team-name aliases, not to same-day leakage or missing match history. The workbook's `Takim_Adi_Denetimi` sheet maps source-specific names to stable team keys (for example, Paderborn / SC Paderborn 07, Lens / RC Lens, and Bournemouth / AFC Bournemouth). Recounting eligibility from `Mac_Duzeyi` after applying these league-scoped keys yields all 385 fixtures with at least three strictly earlier matches for both teams. The repository engine now loads and applies this alias map; a regression test covers alias-based history lookup. A second edge case was found: zero expected goals are valid Poisson inputs and must not cause a forecast to be dropped. The engine now accepts zero lambdas, with a regression test. After these corrections, the simplified replay covers 385 matches per model, matching the canonical sample size.
The prediction-level mismatch was then traced to the exact scaling and clipping rules. The canonical formulas are: home lambda = home team's last-five attack average × away team's last-five goals-conceded average ÷ prior league home average; away lambda = away team's last-five attack average × home team's last-five goals-conceded average ÷ prior league away average. Both lambdas are clipped to [0.15, 4.0]. With league-scoped team aliases, strict prior-day history, these formulas, and the same 0–10 normalized independent-Poisson grid, an independent replay reproduces the canonical metrics to four decimal places:
| Model | Replayed log loss | Replayed Brier | Replayed 1X2 accuracy |
|---|---:|---:|---:|
| Form | 1.2012 | 0.6950 | 47.27% |
| Harman50 | 1.1040 | 0.6601 | 48.05% |
| xG | 1.0953 | 0.6603 | 44.68% |
This is now a matching historical reproduction on the 385-match sample, not evidence of prospective skill. The repository engine has been updated with the formula, alias map, and [0.15, 4.0] clipping bounds. Production promotion still requires untouched prospective locks and broader chronological windows.
A first local attempt to recompute Harman50 accidentally averaged the modal score pair rather than expected-goal lambdas; that exploratory calculation was discarded and is not part of the final engine.

## Operational data limitations
Workbook API sheets (`API_Fikstur`, `API_Sakatliklar`, `API_Oranlar`, `API_Ilk11`) remain empty templates. The source collector has now completed two successful end-to-end runs (2026-12-09, runs 48347047156 and 48348000357); the latest at 16:21 UTC reported: Open-Matchday 15/15 files fetched; ESPN 75/75 requests fetched and 88 events indexed; ESPN event summaries 16/16 fetched; fixture reconciliation 88/88 MATCHED after adding an explicit league-scoped alias crosswalk. This proves one successful snapshot cycle, not permanent uptime or completeness of injuries, odds, confirmed lineups, xG or referee data.
Advanced candidate comparisons are recorded in `audits/ADVANCED_CANDIDATES_THREE_WINDOW_2026-12-09.json`; neither team-strength nor Dixon–Coles clears the date-cluster evidence and all-league window gates. The 29/71 blend has not been retested on the same three windows and remains unpromoted.
A three-window historical diagnostic is recorded in `audits/THREE_WINDOW_HISTORICAL_VALIDATION_2026-12-09.json`. The earliest window fails the minimum 20 matches per league gate (Bundesliga 1; Premier League 11; Serie A 11; Ligue 1 10). Windows 2 and 3 meet the sample gate. Date-cluster bootstrap over 40 date clusters finds xG-vs-Form intervals cross zero for log loss and Brier; Harman50-vs-Form improves log loss but not Brier with confidence (Brier interval crosses zero). These are retrospective comparisons only.
A separate independent core-v1 scoreline replay using the actual goals in `Mac_Duzeyi` records top-1 exact score rates of Form 8.57%, xG 7.79%, Harman50 7.27%; top-three score hit rates of 24.42%, 25.97%, 26.75%; and within-one-goal rates of 49.09%, 56.36%, 55.32%, respectively. These are retrospective score-hit rates, not probability calibration. Window-by-window values are in `audits/CORE_V1_EXACT_SCORE_THREE_WINDOW_2026-12-09.json`.
The latest offline QA run (2026-12-09, run 48347885590) passed all 25 unit tests, including model formulas, aliases, immutable locks, tamper detection, date-cluster validation, prospective lock creation and post-match audit separation.
Automated prospective locks are implemented but currently SKIPPED because the canonical workbook is not present in the GitHub repository's `data/` directory. The workbook has intentionally not been copied into the repository because its xG/source licensing and redistribution rights have not been cleared. No prospective forecast has been locked; current lock count remains zero.

## Required corrective actions (do not promote yet)
1. Keep the canonical workbook immutable; treat it as the current source of truth.
2. Keep the core v1 engine aligned with the canonical workbook; implement advanced research candidates only as separate modules with their own validation.
3. Preserve league-scoped alias mapping and keep the strict prior-calendar-day cutoff covered by regression tests; the former 18-row discrepancy is resolved.
4. Keep the independently computed exact-score/top-3 scoring in the research output, add top-1 score-probability calibration monitoring, and preserve the distinction between hit rate and calibration.
5. Evaluate team-strength reg=2, Dixon-Coles rho=0.025 and 29/71 blend on multiple untouched chronological windows before promotion.
6. Continue source-timestamped collection; add independent, rights-cleared xG, confirmed lineups/injuries, odds and referee/card feeds. Current snapshot only verifies fixtures and ESPN summaries; missing fields remain missing.
7. Do not issue a high-confidence forecast when team mapping, history coverage, or critical lineup data is unresolved.
8. Install the canonical workbook in a private/authorized runner location (not a public repository copy), then activate the already-tested pre-kickoff lock and post-match audit steps.

## Release decision
HOLD. Code tests passing is not model validation. No model promotion, no claim of a complete end-to-end pipeline, and no forecast based on unverified live inputs.
