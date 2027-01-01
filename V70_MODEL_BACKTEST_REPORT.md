# V70 Model Backtest Report
Status: UNVERIFIED / no new V70 backtest executed

Existing baseline reported in V66:
- 21,589 historical match rows; 21,042 scored.
- Three chronological windows.
- Log loss 1.194316; Brier 0.703203; 1X2 accuracy 44.27%.
- Exact score 8.85%; Top-3 exact score 24.47%; within-one-goal 51.33%.

This is a Form-only baseline, not a complete Form vs xG vs Harman comparison. V70 did not change coefficients or run a new backtest. Required next step: inspect exact code/data lineage and execute identical chronological windows per independently licensed source/model. Include scoreline NLL, Top-5, goal MAE and calibration metrics; report sample sizes and uncertainty.
