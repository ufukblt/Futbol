# Forecast lock and audit contract

Use `forecast_locker.py lock forecast.json` only after a forecast is independently reviewed and before kickoff. The lock stores the exact model outputs, source snapshot identifiers, input cutoff and hash in an exclusive-create file. Existing IDs cannot be overwritten.

After kickoff, `forecast_locker.py audit FORECAST_ID actual.json` writes a separate audit file referencing the locked hash. It never edits the prediction. Corrections require a separately versioned audit record; do not overwrite either file.

This is a local/offline persistence utility. It does not fetch live information, does not automatically certify data quality, and does not lock a draft merely because the draft exists.
