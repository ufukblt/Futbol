# V64 — V26 Numerical Engine Reconstruction and Replay Audit

**Superseding decision: RECONSTRUCTED / HISTORICAL NUMERICAL REPLAY PASS. Prospective production promotion remains HOLD.** The V26 model has now been reconstructed from the archived Library notebook and independently replayed against the V26 303-row archive and the V27 102-match strict-date test. The GitHub baseline `offline_model_engine.py` remains a different model family and was not changed.

## 1. Primary reference artifacts

- V26 workbook: `Futbol_Tahmin_Sistemi_v26_Kod_Denetimi_ve_Kadro_Onarimi.xlsx`.
- Canonical source workbook: `2026_27_Futbol_Model_Merkezi_v11_ZAMAN_DUYARLI_TAKIM_GUCU.xlsx`, sheet `Mac_Duzeyi` (529 matches; all home/away xG present).
- Archived model implementation: Library notebook `Futbol_Modeli_Tek_Model_Guncelleme_Motoru.ipynb`, function `fit_league`.
- Independent chronological validation artifact: Library workbook `FUTBOL_MODEL_V27_ASAMA3_120_MAC_ILERİ_TEST.xlsx`, sheets `Ozet`, `102_Mac_Detay`, `18_Mac_Uygun_Degil`.
- New repository implementation: `v26_team_strength_engine.py`; regression tests: `test_v26_team_strength_engine.py`.

## 2. Reconstructed V26 algorithm

The Library notebook establishes the precise objective, resolving the earlier documentation-only gap:

- Two league intercepts: home and away.
- Team attack and defence effects; `log(lambda_home) = home_intercept + attack_home - defence_away`, `log(lambda_away) = away_intercept + attack_away - defence_home`.
- Linear predictors clipped to `[-4, 2.5]` before exponentiation.
- xG treated as a Poisson intensity target; objective is `sum(exp(eta) - xG * eta)` across home and away observations.
- Ridge penalty: `2 * (sum(attack^2) + sum(defence^2)`.
- Zero-sum stabilizer: `100 * (mean(attack)^2 + mean(defence)^2)`.
- L-BFGS-B optimization, maxiter 3000; implementation fails closed if optimizer does not converge or parameters are non-finite.
- V26 archived 1X2 uses temperature `T=0.91`; independent Poisson score grid uses 0–30 goals with residual tail mass folded into the last row/column.

The previous static-coefficient test was valid but answered a different question: applying the final Nov-21 coefficient snapshot to all historical rows is not a chronological replay. It produced 0/303 exact lambdas, because each historical forecast must be refit using only matches before that fixture. The earlier reported static-snapshot MAEs (home 0.1760; away 0.1434) are retained as a warning against final-snapshot leakage, not as evidence that the reconstructed engine fails.

## 3. V26 303-row historical archive replay

Method:
- Matched all 303 V26 `Gecmis_Tahminler` rows to canonical `Mac_Duzeyi` by exact league/date/home/away after canonical name normalization.
- For every target fixture, fitted the V26 ridge model independently on same-league rows with a strictly earlier calendar date. Same-day and future matches were excluded.
- Used the V26 target-venue eligibility rule: the home team must have at least two prior home matches and the away team at least two prior away matches. All 303 archive rows satisfy this rule.
- Applied `T=0.91` to 1X2 probabilities and the 0–30 score grid.

Results:

| Measure | Reconstructed result |
|---|---:|
| Fixture joins | 303 / 303 |
| Eligible under V26 target-venue rule | 303 / 303 |
| Home lambda MAE | 0.00005376 |
| Away lambda MAE | 0.00004589 |
| Maximum home lambda absolute error | 0.00067227 |
| Maximum away lambda absolute error | 0.00037520 |
| Home 1X2 probability MAE | 0.00002632 |
| Draw 1X2 probability MAE | 0.00002576 |
| Away 1X2 probability MAE | 0.00002738 |
| Most-likely exact score agreement | 303 / 303 |

The small non-zero differences are consistent with optimizer-version/tolerance differences; all 303 most-likely score predictions agree. 1X2 percentage values rounded to two decimals agree on 92.4% home, 94.4% draw and 90.1% away cells; the unrounded probability MAEs are about 0.0026 percentage points.

## 4. V27 strict 120-match chronological replay

The V27 reference workbook defines a stricter eligibility rule: each team must have at least two prior home and two prior away matches in the same league. It records 102 eligible matches and 18 excluded matches from the 120-match window 2026-10-31 through 2026-11-21.

Independent replay used the same V26 objective, strictly prior same-league rows, and the stricter `both_venues` gate. Results on all 102 eligible rows:

| Measure | Replay error vs V27 workbook |
|---|---:|
| Home lambda MAE | 0.00003369 |
| Away lambda MAE | 0.00002436 |
| Maximum home lambda absolute error | 0.00021981 |
| Maximum away lambda absolute error | 0.00010483 |
| Exact-score NLL MAE | 0.00002703 |
| Top-three score probability-mass MAE | 0.00000423 |
| Team-goal MAE metric difference | 0.00002139 |
| 1X2 log-loss MAE | 0.00003910 |
| 1X2 Brier MAE | 0.00002612 |
| Most-likely score hit agreement | 102 / 102 |

Important calibration distinction: V27 Stage-3 TeamStrength comparison metrics use raw 1X2 probabilities (`T=1.0`); the V26 archived 303-row model uses `T=0.91`. The replay compared each against the correct reference setting. The 102-match V27 set is a historical replay, not immutable pre-kickoff locks.

## 5. New repository implementation and guardrails

`v26_team_strength_engine.py` now implements the independently reconstructed algorithm as a separate research engine. It supports:
- V26 `target_venue` eligibility and V27 stricter `both_venues` eligibility.
- Strictly earlier UTC calendar date filtering; same-day rows are excluded.
- Missing xG rows excluded from fitting and eligibility, never converted to zero.
- Optimizer convergence and finite-parameter checks.
- Independent Poisson score grid, 1X2 probabilities, temperature calibration and top-score outputs.
- Explicit `RESEARCH_ONLY_NOT_PROMOTED` status.

`test_v26_team_strength_engine.py` tests the optimizer, target-venue and both-venue gates, same-day/future leakage resistance, missing/NaN xG handling, score-grid normalization and invalid inputs. `requirements.txt` now explicitly includes NumPy and SciPy, and the Python CI workflow includes this test file.

## 6. What this proves — and what it does not

**Proven:** V26's archived ridge model has been reconstructed to high numerical agreement on the 303-row V26 archive and the 102-row V27 strict-date replay. The static final coefficient table must not be reused as a historical coefficient state; chronological refitting is required.

**Not proven:** prospective performance, true immutable kickoff locks, live data availability at historical cutoffs, full five-league current provider coverage, or production readiness. The Library workbooks record zero accepted prospective live locks. No historical replay row has been relabelled as a prospective lock.

## 7. Release decision

- V26 algorithm reconstruction: **PASS**.
- V26 303-row chronological numerical replay: **PASS WITH SMALL OPTIMIZER TOLERANCE DIFFERENCES**.
- V27 102-row strict-date numerical replay: **PASS WITH SMALL OPTIMIZER TOLERANCE DIFFERENCES**.
- GitHub baseline Form/xG/Harman50 engine: **UNCHANGED**.
- V26 candidate promotion: **HOLD — prospective lock and data-source gates remain open**.
- Main branch merge / Phase 2: **NOT AUTHORIZED**.