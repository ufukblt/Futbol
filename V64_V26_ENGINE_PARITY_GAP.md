# V64 — V26 vs GitHub Engine Parity: Architecture Gap Audit

**Decision: OPEN / BLOCKED — numerical parity is not established.** This is a read-only architecture audit. No model code, workbook cells, coefficients, historical predictions or locks were changed.

## 1. Artifacts inspected

- V26 workbook: `Futbol_Tahmin_Sistemi_v26_Kod_Denetimi_ve_Kadro_Onarimi.xlsx` (Library copy, read-only).
- Canonical 529-match workbook: `2026_27_Futbol_Model_Merkezi_v11_ZAMAN_DUYARLI_TAKIM_GUCU.xlsx` (Library copy, read-only).
- Repository candidate: `offline_model_engine.py` and its tests/documentation on `v64-phase1-remediation`.

## 2. V26 model specification found in workbook

The V26 workbook's `Yontem_ve_Kurallar`, `Lig_Parametreleri`, `Takim_Katsayilari`, `Gecmis_Tahminler` and `v26_Kod_Audit` sheets describe a calibrated team-strength Poisson model:

- Separate home and away log-linear expected-goal equations.
- League intercepts plus team attack and defense effects.
- Ridge regularization; selected penalty is 2.
- xG is the target variable for team-strength fitting.
- Three-way probabilities use temperature calibration T=0.91 in the archived v12/v26 historical model description.
- The workbook's 303-row forecast archive is split into 212 training and 91 control rows; it is a historical archive, not immutable kickoff-lock evidence.
- V26's later 120-match strict-date holdout separately reports its own metrics. Its train-only global lambda multiplier was rejected because exact-score NLL, top-3 and goal MAE worsened. The workbook records zero accepted prospective live locks.

## 3. GitHub offline engine specification

The repository's `offline_model_engine.py` is a different model family:

- Form: last five completed matches across all venues, goals for/against, scaled by league home/away goal baselines.
- xG: last five completed matches across all venues, xG/xGA, scaled by league xG baselines.
- Harman50: arithmetic mean of Form and xG lambdas.
- Independent Poisson score distribution; lambda bounded to [0.15, 4.0].
- At least three team-history rows; strictly earlier calendar dates only.
- It does not implement V26's ridge-fitted team attack/defense coefficients or its temperature calibration path.

The README's four-decimal parity statement refers to the repository's own three Form/xG/Harman50 walk-forward implementation against the canonical workbook's corresponding v1 walk-forward sample. It must not be interpreted as parity with the separate V26 ridge team-strength model.

## 4. What is already proven — and what is not

The existing read-only workbook-to-workbook audit establishes 303/303 fixture-key alignment between canonical `Takim_Gucu_Tahminleri` and V26 `Gecmis_Tahminler`, exact home/away lambdas and top-score agreement, with 1X2 probabilities matching the documented transform within percentage rounding. This proves stored workbook consistency only.

It does **not** prove that GitHub `offline_model_engine.py` reproduces V26. The two implementations use different feature windows, estimators, coefficient structures and calibration. Comparing their outputs without first aligning the model definitions would be a misleading test.

## 5. Required safe next step

Implement V26 as a separate, explicitly named research engine/candidate; do not replace Form, xG or Harman50. Refit league/team coefficients independently at each chronological cutoff using only strictly prior match-level xG rows, preserve same-day exclusion, reproduce V26's ridge penalty and probability calibration, and compare per-fixture lambdas, 1X2 probabilities and score distributions against an independently reconstructed V26 reference. If V26 historical per-cutoff coefficients or enough source inputs are unavailable, mark those rows non-comparable rather than using full-season coefficients that leak future information.

Acceptance requires: exact fixture joins; no duplicate keys; zero post-cutoff inputs; deterministic coefficients; explicit numerical tolerances; per-league error distributions; 212/91 archive split and separate 120-match holdout reported independently; and a regression test proving future rows cannot affect earlier forecasts.

## 6. Release decision

- V26 numerical engine parity: **OPEN**.
- Workbook-to-workbook consistency: **PASS, limited to the documented 303 rows**.
- Prospective locks: **0 accepted** in the inspected V26 workbook; no retrospective row is re-labelled as a live lock.
- No model promotion, no main-branch change, no Phase 2.


## 7. Static V26 coefficient snapshot is not a historical replay key

A direct read-only calculation reapplied the V26 workbook's currently stored `Lig_Parametreleri` and `Takim_Katsayilari` to all 303 rows in `Gecmis_Tahminler`, using the workbook's documented log-linear equations. Team and league coefficients were present for all 303 rows, but the recomputed values matched neither stored lambda exactly in any row:

- Home lambda mean absolute difference: **0.1760** (0/303 exact).
- Away lambda mean absolute difference: **0.1434** (0/303 exact).

This is consistent with the stored coefficient sheets being a later/current coefficient snapshot rather than the per-fixture historical coefficient states. It confirms that simply applying the workbook's final coefficient table cannot reproduce its historical forecast archive. A chronological refit or per-cutoff coefficient snapshots are required. The calculation was read-only and did not alter either workbook.
