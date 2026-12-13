# V64 — V26 TeamStrength vs Form / xG / Harman50: 3-window comparison

**Date:** 2026-12-13  
**Scope:** retrospective chronological replay on the canonical 529-match archive; no prospective lock or production promotion.

## 1. Comparison design

- Canonical inputs: 529 match rows from `Mac_Duzeyi` in `2026_27_Futbol_Model_Merkezi_v11_ZAMAN_DUYARLI_TAKIM_GUCU.xlsx`.
- V26 TeamStrength: chronological ridge Poisson xG attack/defence model, one refit per target fixture using only strictly earlier same-league dates; V26 target-venue eligibility; raw 1X2 shown in the primary comparison.
- Form, xG and Harman50: existing 529-match offline backtest archive, kept as three separate model arms. Their archived per-fixture forecasts also use strictly earlier dates and exclude same-day matches.
- Exact common fixture intersection: **301 matches** with all four model arms. The V26 archive has 303 fixtures; two do not have Form/Harman50 forecasts and are excluded from the common comparison, not scored as failures.
- Brier is the sum of squared 1X2 errors on the 0–2 scale. Exact score is the archived most-likely score hit rate.
- No model outputs were averaged or blended. V26 TeamStrength is a separate candidate from last-five xG and Harman50.

## 2. Overall common-sample results — raw probabilities

| Model | N | 1X2 log loss | Brier (0–2) | 1X2 accuracy | Exact score |
|---|---:|---:|---:|---:|---:|
| Form | 301 | 1.10560 | 0.64397 | 49.50% | 7.97% |
| xG (last-five) | 301 | 1.00268 | 0.59848 | 48.50% | 11.63% |
| Harman50 | 301 | 1.01252 | 0.60317 | **54.15%** | 10.63% |
| V26 TeamStrength (raw) | 301 | **0.97089** | **0.57709** | 53.16% | **12.29%** |

V26 TeamStrength has the best overall log loss, Brier and exact-score hit rate in this retrospective common sample. Harman50 has the best 1X2 accuracy. These metrics answer different questions; the result does not justify merging the models.

## 3. Three non-overlapping chronological windows — raw probabilities

| Window | N | Model | Log loss | Brier (0–2) | 1X2 accuracy | Exact score |
|---|---:|---|---:|---:|---:|---:|
| W1 · 12–30 Sep | 42 | Form | 1.17280 | 0.65876 | 47.62% | 7.14% |
|  |  | xG | 1.03930 | 0.62699 | 50.00% | 16.67% |
|  |  | Harman50 | 1.05263 | 0.62464 | **54.76%** | 16.67% |
|  |  | V26 TeamStrength | **1.02346** | **0.61449** | 45.24% | **19.05%** |
| W2 · 1–31 Oct | 179 | Form | 1.10233 | 0.64498 | 48.04% | 7.82% |
|  |  | xG | 1.01637 | 0.60779 | 48.04% | 10.06% |
|  |  | Harman50 | 1.01831 | 0.60747 | **53.07%** | 10.61% |
|  |  | V26 TeamStrength | **0.99259** | **0.59293** | 50.28% | 10.06% |
| W3 · 1–21 Nov | 80 | Form | 1.07765 | 0.63394 | 53.75% | 8.75% |
|  |  | xG | 0.95284 | 0.56266 | 48.75% | 12.50% |
|  |  | Harman50 | 0.97851 | 0.58226 | 56.25% | 7.50% |
|  |  | V26 TeamStrength | **0.89473** | **0.52200** | **63.75%** | **13.75%** |

V26 TeamStrength leads log loss and Brier in each window, but not 1X2 accuracy in W1/W2. Window sizes are uneven; W1 and W3 are small. Treat this as a descriptive stability check, not three independent prospective trials.

## 4. Original V26 control period — calibration kept separate

The V26 workbook split 303 rows chronologically into 212 training and 91 control fixtures. The original temperature `T=0.91` was selected on the training rows only. On the full 91-row control period:

| V26 variant | N | Log loss | Brier (0–2) | 1X2 accuracy | Exact score |
|---|---:|---:|---:|---:|---:|
| Raw (T=1.00) | 91 | 0.90499 | 0.52958 | 62.64% | 13.19% |
| Archived calibration (T=0.91) | 91 | **0.89505** | **0.52257** | 62.64% | 13.19% |

For a secondary same-procedure calibration comparison, temperature was independently grid-searched on the same 210 common training fixtures for each arm, then applied to the 91 control fixtures. Results:

| Model | Train-only T | Control log loss | Control Brier (0–2) | Accuracy | Exact score |
|---|---:|---:|---:|---:|---:|
| Form | 2.00* | 0.99996 | 0.59373 | 54.95% | 9.89% |
| xG | 1.32 | 0.96866 | 0.57389 | 49.45% | 12.09% |
| Harman50 | 1.49 | 0.96961 | 0.57442 | 58.24% | 8.79% |
| V26 TeamStrength | 0.89 | **0.89279** | **0.52099** | **62.64%** | **13.19%** |

*Form's optimum hit the upper edge of the tested temperature grid (2.00), so that calibration is not stable and should not be treated as a final setting. The V26 fitted T=0.89 is close to the archived T=0.91; the archived V26 setting remains unchanged.*

## 5. Paired bootstrap on the 91-row control set

Using 20,000 paired resamples of per-match losses, with V26 TeamStrength calibrated using T=0.89 fitted on the 210 common training rows. Difference is V26 minus comparator; negative favors V26.

| Comparator | Log-loss mean difference | 95% paired bootstrap CI | Brier mean difference | 95% paired bootstrap CI |
|---|---:|---|---:|---|
| Form | -0.10717 | [-0.18786, -0.02697] | -0.07274 | [-0.12776, -0.01739] |
| xG | -0.07587 | [-0.12363, -0.02629] | -0.05290 | [-0.08668, -0.01811] |
| Harman50 | -0.07681 | [-0.13794, -0.01518] | -0.05344 | [-0.09533, -0.01036] |

All intervals are below zero in this retrospective holdout. This is encouraging but not a substitute for a larger, genuinely prospective test; the holdout contains only 91 matches from one early-season archive and is not a live lock set.

## 6. Decisions and limits

- Keep Form, recent xG, Harman50 and V26 TeamStrength as separate model families. Do not blend their outputs or weights on this evidence alone.
- V26 TeamStrength is the strongest current challenger on 1X2 log loss/Brier and exact-score hit rate in this sample; Harman50 retains the highest overall 1X2 accuracy.
- Exact-score accuracy remains low for every arm (roughly 8–12% overall); high confidence exact-score claims are not justified.
- Two Form/Harman forecasts absent from the common sample remain missing; no imputation was made.
- All results are retrospective replays from the same canonical 529-match source archive, with no independent second-provider xG corroboration for those historical rows.
- No genuine immutable pre-kickoff lock was created by this comparison. The existing accepted prospective-lock count remains zero.
- Model promotion, main merge, Phase 2 and production release remain **HOLD**.

## References

- Canonical workbook: `2026_27_Futbol_Model_Merkezi_v11_ZAMAN_DUYARLI_TAKIM_GUCU.xlsx`.
- Offline backtest workbook: `Futbol_529_Mac_Offline_Backtest_Raporu.xlsx`.
- V26 archived model QA workbook: `FUTBOL_MODEL_XGMIND_TAMAMLANDI_QA_V1.xlsx`.
- V26 chronological engine: `v26_team_strength_engine.py`.
- V26 engine replay audit: `V64_V26_ENGINE_PARITY_GAP.md`.