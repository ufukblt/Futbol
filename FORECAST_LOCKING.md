# Forecast lock and audit contract

Use `forecast_locker.py lock forecast.json` only after a forecast is independently reviewed and before kickoff. The lock stores the exact model outputs, source snapshot identifiers, input cutoff and hash in an exclusive-create file. Existing IDs cannot be overwritten.

After kickoff, `forecast_locker.py audit FORECAST_ID actual.json` writes a separate audit file referencing the locked hash. It never edits the prediction. Corrections require a separately versioned audit record; do not overwrite either file.

This is a local/offline persistence utility. It does not fetch live information, does not automatically certify data quality, and does not lock a draft merely because the draft exists.


## Current pre-kickoff eligibility guard (V71)

The automatic prospective path now has a stricter gate:

- It merges only completed Open-Matchday score rows from the timestamped snapshot into the canonical workbook's Form history. Team names must match the workbook's explicit league-scoped alias sheet; no fuzzy fallback is used for imported history.
- Duplicate fixture rows with conflicting scores are excluded and recorded. Future-dated result rows are ignored.
- All same-calendar-day matches are excluded from a target fixture's history.
- Both teams must have a prior league match within 14 days of the target fixture. Stale or missing history blocks the lock.
- Only the Form track is locked by this path. xG and Harman are stored as null until a point-in-time xG source and its usage rights are cleared for this prediction use. Historical workbook xG is not silently reused.
- The lock includes hashes for the private canonical workbook, Open-Matchday snapshot manifest, ESPN snapshot manifest and fixture reconciliation.
- A lock can be written only when the source manifests are no more than 12 hours old and are not future-dated.

The canonical workbook is intentionally not committed to the public repository. The daily workflow therefore continues to skip lock creation until a secure private runner-side delivery path is configured. A skipped run is not counted as a forecast lock.
