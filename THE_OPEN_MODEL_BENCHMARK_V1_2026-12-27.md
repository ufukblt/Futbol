# The Open Model — Independent Benchmark Track V1

Date: 2026-12-27 (Europe/Istanbul)

## Decision
Adopt The Open Model as an **independent external benchmark** for the five 2026/27 leagues. Do not copy it into or blend it with Form, xG, Harman, PitchAPI, XGMind, 11footy, OpenPlay, or the 529-match archive.

Repository: https://github.com/Hicruben/theopenmodel
Website/data: https://theopenmodel.com/data/
Code licence: MIT. Published prediction data licence: CC BY 4.0. Required attribution: "Data: The Open Model (theopenmodel.com), CC BY 4.0."

## What is being adopted now
- Use the published prediction ledger as a frozen, independently timestamped 1X2 benchmark.
- Preserve each downloaded CSV snapshot with retrieval timestamp and SHA-256.
- Validate every row's kickoff and lock timestamps; reject rows not strictly locked before kickoff.
- Calculate independent 1X2 top-pick accuracy, multiclass Brier score and log loss.
- Keep the raw snapshot and audit report local to the run output; do not upload raw provider data to the public repository or Supabase.

## Critical limitation for our target
The published `predictions.csv` contains 1X2 probabilities, model pick, lock date and final score. It does **not** publish an exact-score probability grid or predicted home/away goal means. Therefore exact-score accuracy, Top-3/Top-5 score accuracy and Goal MAE are NOT AVAILABLE from this public ledger. Do not infer or fabricate them.

The source code's match engine is Elo → expected goals → Dixon-Coles score grid. The public repository's data layer uses ClubElo plus API-Football roster membership; API-Football availability and licence must be independently checked before attempting a local reproduction. This initial benchmark does not call API-Football.

## Reproducible audit
Run:
```bash
python scripts/the_open_model_benchmark.py
```
Optional:
```bash
python scripts/the_open_model_benchmark.py --out-dir /path/to/private/output
```

Outputs:
- immutable-by-convention timestamped CSV snapshot named with its SHA-256 prefix;
- JSON audit with row counts, lock validation, rejected rows and 1X2 metrics.

The script uses Python standard library only. It does not access or mutate Supabase, GitHub Actions secrets, the main workbook, or prediction-lock tables.

## Acceptance plan
1. Run the ledger audit and retain the first successful snapshot/hash.
2. Independently reconcile league coverage, team names and match IDs against our fixture registry. Unmatched rows remain UNKNOWN; no fuzzy auto-merge into canonical records.
3. Compare on the exact same settled matches and identical as-of cutoff against internal model tracks. Report per-league sample sizes and confidence intervals.
4. For exact-score use, reproduce the published method only in a separate experimental module after verifying all inputs and source timestamps. Do not assume public 1X2 data is a score forecast.
5. Do not promote this benchmark to production until its data lineage, pre-kickoff locks, rights and walk-forward results pass review.

## Explicit non-actions
- No changes to the 529-match archive.
- No changes to existing model coefficients or production predictions.
- No merge of external team/player data into internal feature tables.
- No Phase 2 start; Phase 1 remains HOLD.
- No automatic schedule or background ingestion in V1.

## Current status
`ADOPTED_AS_EXTERNAL_1X2_BENCHMARK; AUDIT_SCRIPT_ADDED; LIVE_SNAPSHOT_NOT_YET_FETCHED; EXACT_SCORE_METRICS_UNAVAILABLE_FROM_PUBLIC_LEDGER; PRODUCTION_NOT_APPROVED`.
