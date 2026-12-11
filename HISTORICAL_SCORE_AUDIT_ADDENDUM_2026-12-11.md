# Addendum — historical score audit findings (2026-12-11)

This addendum is based on direct inspection of the Library files:
- `FUTBOL_MODEL_XGMIND_V17_20261205_MAC_AUDITI.xlsx`, sheets `S64_Free_Source_Plan_V16` through `S68_Result_Analysis_20261205`, `S50_Release_Gate`, `S51_Release_Gate`, `S42_QA_and_Next_Gates`, `S43_Release_Gates`.
- `Futbol_529_Mac_Offline_Backtest_Raporu.xlsx`.
- `34_Asama_Orijinal_Arsiv_Gercek_Dogrulama.xlsx`.

## Confirmed quantitative evidence

### 529-match common-sample comparison
The offline backtest report shows 359 common fixtures:
- Form: 1X2 log loss 1.1092; Brier(0-2) 0.6512; 1X2 accuracy 49.30%; exact score 7.80%; both team goals within ±1 = 50.42%.
- xG: 1X2 log loss 1.0202; Brier(0-2) 0.6100; 1X2 accuracy 47.35%; exact score 11.14%; both team goals within ±1 = 59.89%.
- Harman50: 1X2 log loss 1.0235; Brier(0-2) 0.6124; 1X2 accuracy 52.09%; exact score 9.19%; both team goals within ±1 = 56.55%.

Interpretation: no universal winner. xG leads the listed probability and score metrics; Harman50 leads 1X2 hit rate. Preserve target-specific model arms.

### 120-match holdout / score calibration
The Stage34 report records:
- Exact-score Top-1 = 13.73%; Top-3 = 34.31%; full-tail NLL = 2.8114.
- Home-goal MAE = 0.8937; away-goal MAE = 0.8230.
- Both goals within ±1 = 75.49%.
- Dixon-Coles corrected Top-1 = 11.76%; Top-3 = 34.31%; NLL = 2.8589.
- No immutable kickoff lock; this remains historical replay, not prospective validation.

Decision: do not promote Dixon-Coles or claim exact-score model readiness.

### 25-match frozen-prediction audit (2026-12-05)
The workbook records 25 screenshot-listed completed matches:
- Exact scores: 2/25 = 8%.
- 1X2 correct: 8/25 = 32%.
- Mean absolute team-goal error: 1.02.
- Actual outcomes: home 11, draw 7, away 7.
- Predicted outcomes: home 13, draw 8, away 4.
- Serie A: 0/3 correct 1X2 in this sample.
- Source limitation: selected screenshot fixtures only; no complete independent source timestamps, odds, xG, or lineup evidence.

Decision: retain as outcome-only audit. Do not alter frozen predictions or recalibrate on this single batch. Investigate away-win underprediction and league-specific errors on a later untouched prospective sample.

## Source and automation constraints

- API-Football free plan recorded as 100 requests/day; existing design caps at 80. Five league fixture requests plus four detail calls per match means only about 18 matches/day can receive all four detail types under the cap. Prioritize lineup/injury/odds, queue the remainder, and record quota headers.
- API-Football has no key in the inspected release gate; live coverage is not tested.
- Open-Matchday has a non-commercial compilation restriction in the recorded plan; OpenFootball is CC0 but coverage/update freshness needs checking.
- StatsBomb Open Data is selected tournaments/seasons only and non-commercial under the recorded terms.
- 11footy is CC BY-NC 4.0; do not use for commercial distribution.
- Football-data.co.uk terms in the inspected plan disallow AI/bot/scraper data-training products; do not ingest into the model.
- PitchAPI terms/reuse unclear; sandbox probe only, not a production model input.
- Understat/FBref should not be scraped as an assumed licensed free API.
- Big Chances must remain unavailable unless the provider supplies that field; do not infer it from xG thresholds.
- Historical odds and pre-match odds remain separate; opening/closing movement requires timestamped snapshots.
- Prospective real locks remain 0 in the inspected release gate. Synthetic tests do not count.

## Revised priority order

1. Locate and securely provide the exact canonical v11 workbook, verify its SHA-256 against the archived value `20d12d701f64a0117461baedb4227410a090c152de518a07169cceed56e936d2`, and validate sheet/schema. Do not substitute a QA workbook.
2. Repair the forecast pipeline so missing private workbook produces an explicit failed/skipped status, not a green successful run.
3. Complete season-scoped team ID/alias mapping. The inspected XGMind mapping sheet reports unresolved roster gaps; no fuzzy joins.
4. Add a timestamped xG challenger input and test against the existing xG source without overwriting it.
5. Probe API-Football only if a key is already available in the connected environment; otherwise leave lineup/injury/odds coverage unknown and do not ask the user to provide credentials as a prerequisite for all other work.
6. Correct home/away feature leakage/omission in the model as a separate challenger, then compare with chronological folds.
7. Begin immutable prospective forecast locks and outcome-only audits. Release remains HOLD until >=100 genuine locks across 3 chronological windows, all 5 leagues, and >=20 per league, with paired model promotion gates passed.

## Current status

No production model has been promoted. Historical evidence has been inspected more deeply; no new forecast locks have been created. The immediate work is canonical workbook recovery and pipeline integrity, not adding more speculative features.
