# Forecast lock and audit contract

Use `forecast_locker.py lock forecast.json` only after a forecast is independently reviewed and before kickoff. The lock stores the exact model outputs, source snapshot identifiers, input cutoff and hash in an exclusive-create file. Existing IDs cannot be overwritten.

After kickoff, `forecast_locker.py audit FORECAST_ID actual.json` writes a separate audit file referencing the locked hash. It never edits the prediction. Corrections require a separately versioned audit record; do not overwrite either file.

This is a local/offline persistence utility. It does not fetch live information, does not automatically certify data quality, and does not lock a draft merely because the draft exists.


## V64 source-history and league freshness gate

The prospective lock runner must be given the exact normalized files generated from the same Open-Matchday snapshot as the manifest:

```bash
python create_prospective_locks.py \
  --workbook /private/path/2026_27_Futbol_Model_Merkezi_v11_ZAMAN_DUYARLI_TAKIM_GUCU.xlsx \
  --reconciliation reconciliation_reports/latest.json \
  --espn espn_snapshots/latest.json \
  --open-manifest data_snapshots/latest.json \
  --normalized-fixtures normalized_data/normalized_fixtures.csv \
  --normalized-observations normalized_data/normalized_observations.csv \
  --alias-registry team_alias_registry_v64.json
```

Run this only in a private/local environment when the canonical workbook and source files are available. Do not upload the private workbook or raw provider payloads to the public repository.

Before creating any lock, the runner:
- verifies the normalized fixture/result hashes and capture timestamps against the exact Open-Matchday manifest records;
- accepts only complete home/away goal pairs from the same source snapshot, captured no later than the prediction cutoff and for matches kicked off strictly before that cutoff;
- resolves teams only through the explicit Open-Matchday league alias registry;
- blocks an entire league if its latest verified result is older than 72 hours, or if a fixture in the preceding 72 hours is overdue by more than six hours and still unresolved, including a fixture marked completed without a verified score;
- requires at least 10 prior same-league matches per team and latest team history no older than 14 days.

The normalized Open-Matchday history is restricted/non-commercial research input. Form may be emitted as a separate research-only arm when all gates pass. The current normalized result feed contains no PIT xG; xG and Harman50 must remain null until a separate fresh xG source is verified. Do not borrow stale workbook xG to fill missing recent xG.

A recent snapshot retrieval time alone does not certify result completeness. Any overdue unresolved matchday blocks that league, even if the remaining historical rows satisfy the 10-match and 14-day gates.


The Open-Matchday manifest must also contain `upstream_build_summary` captured from the provider's `build_summary.json`. The runner checks the upstream `generated_at_utc`, `freshness_status` and SHA-256; each fixture/result record must carry the same build-summary hash. For every league, the normalized latest completed-result date must match the upstream build summary's `upstream_latest_result_date`. A new download timestamp does not override an old upstream build or missing result rows.
