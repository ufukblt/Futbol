# 529-match offline backtest — research result

Source: `2026_27_Futbol_Model_Merkezi_v11_ZAMAN_DUYARLI_TAKIM_GUCU.xlsx`, `Mac_Duzeyi` sheet.
Coverage: 529 completed matches, 2026-08-15 through 2026-11-21, five leagues. The source sheet contains paired xG for all 529 rows.

Method: strictly earlier calendar dates only (same-day matches excluded); last five completed team matches across venues; Form uses goals for/against, xG uses xG/xGA and skips unavailable windows; Harman50 is the 50/50 arithmetic average of Form and xG expected-goal rates. Independent Poisson score grid. Standard three-class Brier score is sum of squared probability errors (0–2 scale).

## Overall results
| Model | Forecasts | Log loss | Brier | 1X2 accuracy | Exact score | Within ±1 |
|---|---:|---:|---:|---:|---:|---:|
| Form | 359 | 1.1092 | 0.6512 | 49.30% | 7.80% | 50.42% |
| xG | 367 | 1.0284 | 0.6155 | 46.87% | 10.90% | 59.13% |
| Harman50 | 359 | 1.0235 | 0.6124 | 52.09% | 9.19% | 56.55% |

## Same 359-match cohort
| Model | Forecasts | Log loss | Brier | 1X2 accuracy | Exact score | Within ±1 |
|---|---:|---:|---:|---:|---:|---:|
| Form | 359 | 1.1092 | 0.6512 | 49.30% | 7.80% | 50.42% |
| xG | 359 | 1.0202 | 0.6100 | 47.35% | 11.14% | 59.89% |
| Harman50 | 359 | 1.0235 | 0.6124 | 52.09% | 9.19% | 56.55% |

## Decision
Harman50 has the best 1X2 accuracy and log loss on the shared sample, while xG has the best exact-score rate and ±1 proximity. This is a retrospective 359-match common-sample comparison, not prospective evidence. No model is promoted. Keep Form, xG and Harman50 separate pending at least 100 immutable pre-kickoff forecast locks and untouched chronological evaluation windows.

The existing workbook's `Model_Genel_Test` reports a different 385-match backtest. It is retained as a separate reference, not merged into this result because its sample/method details are not identical.
