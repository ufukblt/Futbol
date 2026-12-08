# Offline model layer

This repository keeps the data collectors separate from the offline forecasting and audit layer.

## Historical source of truth
The canonical 2026/27 workbook is an input artifact, not rewritten by this code. Place a copy at:
`data/2026_27_Futbol_Model_Merkezi_v11_ZAMAN_DUYARLI_TAKIM_GUCU.xlsx`
or pass `--workbook PATH`.

## Offline engine
`offline_model_engine.py` implements three separate research tracks:
- Form: last five completed matches across all venues, scaled by league home/away baselines, goals for/against.
- xG: same last-five method using xG/xGA; unavailable if any required xG observation is missing.
- Harman50: arithmetic 50/50 average of the Form and xG expected-goal rates, only when both exist.

Each match is evaluated chronologically using strictly earlier calendar dates; same-day matches are excluded. Independent Poisson score grids produce exact-score and 1X2 probabilities. Backtest outputs are separated by model. This is a transparent reproduction of the documented v1 method, not the later ridge team-strength model and not a promotion decision.

Run:
```bash
pip install -r requirements.txt
python offline_model_engine.py --workbook data/2026_27_Futbol_Model_Merkezi_v11_ZAMAN_DUYARLI_TAKIM_GUCU.xlsx
```
Outputs are written to `offline_outputs/`.

For draft predictions, pass a CSV with `league,date,home,away` columns:
```bash
python offline_model_engine.py --fixtures fixtures.csv
```
Draft predictions are never automatically locked. The lock schema is in `forecast_lock_schema.json`; a later operational locking service must persist the exact inputs and immutable timestamp before kickoff.

## Boundaries
- Does not fetch live data.
- Does not change the historical workbook or prior forecasts.
- Does not invent missing xG, lineups, injuries, odds, referee or card information.
- No model is promoted based on retrospective metrics alone.
- Source licenses apply. open-matchday is informational/non-commercial with attribution; 11footy is CC BY-NC 4.0. Review each provider's terms before redistribution or commercial use.

## Tests
`python -m unittest -v test_offline_model_engine.py`
