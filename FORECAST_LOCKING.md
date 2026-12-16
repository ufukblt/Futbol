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

## Updated operational status (2026-12-16)

The earlier note that lock creation was skipped because the private workbook was unavailable is superseded.

- The private canonical workbook is delivered through the Supabase private-model-fetch Edge Function using GitHub OIDC. Daily run 49895954587 fetched it only into runner temporary storage and verified the exact approved SHA-256: `20d12d701f64a0117461baedb4227410a090c152de518a07169cceed56e936d2`. It was not committed or uploaded as an artifact.
- The Form-only prospective path is active. Current read-only database counts: 390 Form-only locks, with 72 Bundesliga, 79 La Liga, 47 Ligue 1, 101 Premier League and 91 Serie A. Each league has at least 20 distinct fixture locks.
- All 390 Form rows passed timestamp-order, hash-format, three-source-snapshot and Form-only scope checks. The local public lock-file audit passed 390/390 SHA-256 recomputations.
- The latest daily run created no additional lock because eligible fixtures were already locked; this is not a skipped-workbook run.
- The 48-hour kickoff horizon is specific to the PitchAPI full-model lock path and its `football-forecast-lock-ingest` function. The separate Form-only path has no 48-hour maximum; it requires fresh source snapshots, a recent lock submission, and `input_cutoff <= created_at <= locked_at < kickoff`. Do not discard valid Form-only locks merely because kickoff was more than 48 hours away.

The 9 PitchAPI full-model records remain separate from the 390 Form-only records. Their original payload hashes cannot be reconstructed from database-normalized timestamps; the forward payload verifier is in place, and historic rows must not be rewritten.

Phase 1 remains OPEN / HOLD: the prospective Form lock count is now sufficient, but outcome audits, current-season Bundesliga date-cluster validation, point-in-time xG, provider rights, and remaining source/restore gates are still open.
