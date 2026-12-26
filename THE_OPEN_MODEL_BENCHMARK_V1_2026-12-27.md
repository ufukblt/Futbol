# The Open Model — Independent Benchmark Track V1

Date: 2026-12-27 (Europe/Istanbul)

## Decision
Adopt The Open Model as an **independent external benchmark** for the five 2026/27 leagues. Do not copy it into or blend it with Form, xG, Harman, PitchAPI, XGMind, 11footy, OpenPlay, or the 529-match archive.

Repository: https://github.com/Hicruben/theopenmodel
Website/data: https://theopenmodel.com/data/
Code licence: MIT. Published prediction data licence: CC BY 4.0. Required attribution: "Data: The Open Model (theopenmodel.com), CC BY 4.0."

## What is being adopted
- Use the published prediction ledger as a frozen, independently timestamped 1X2 benchmark.
- Preserve each downloaded CSV snapshot with retrieval timestamp and SHA-256.
- Validate every row's kickoff and lock date; same-day date-only locks are rejected unless their commit timestamp can be independently verified.
- Reconcile final score with result and reported correct flag before scoring.
- Calculate 1X2 top-pick accuracy, multiclass Brier score and log loss, including league-level breakdowns and Wilson confidence intervals.
- Keep raw snapshots and audit reports in local run output; do not upload provider data to Supabase or public repository.

## Source-model findings
- Match engine: ClubElo rating → expected goals → Dixon-Coles correction (rho -0.13) → 0–5+ score grid.
- Constants: home advantage +65 Elo; expected-goal mapping 1.35 + Elo difference / 400, clipped to 0.3–3.5.
- Public prediction ledger provides 1X2 probabilities, lock date, teams, kickoff and final result; it does not provide per-score probabilities or expected goals for each match.
- Public code's league roster file contains API-Football team IDs and logos. Its build pipeline attempts API-Football refresh but retains prior snapshots when the key is absent or refresh fails. Current data freshness and roster completeness must therefore be audited rather than assumed.
- Public ClubElo file is a current snapshot, not a historical as-of rating for each match. Never use today's Elo ratings to backtest old matches; that would introduce look-ahead bias.
- The website's own public record reports 224/442 top picks correct (about 50.7%). Treat this as a source claim until our CSV snapshot and row-level audit reproduce it. Its club-model validation is a separate three-season top-five-league backtest and must be evaluated independently from its international World Cup backtest.

## Exact-score reproduction
`scripts/the_open_model_score_engine.py` is a standard-library Python port of the public Dixon-Coles score-grid code. It is tested for normalization, probability bounds, ranking order, and home-advantage behaviour.

This engine is NOT yet a historical exact-score backtest. It can only be evaluated on fixtures with verified team Elo ratings timestamped strictly before kickoff. The public ledger alone does not expose exact-score probability grids; the current Elo download cannot be substituted for historical ratings.

Run tests:
```bash
python -m unittest discover -s scripts -p 'test_the_open_model*.py' -v
```

## Reproducible ledger audit
Run:
```bash
python scripts/the_open_model_benchmark.py
```
Optional:
```bash
python scripts/the_open_model_benchmark.py --out-dir /path/to/private/output
```

Outputs:
- timestamped CSV snapshot named with its SHA-256 prefix;
- JSON audit with lock validation, rejected rows, per-league counts and 1X2 metrics.

## Acceptance plan
1. Run the ledger audit and retain the first successful snapshot/hash.
2. Independently reconcile league coverage, team names and match IDs against our fixture registry. Unmatched rows remain UNKNOWN; no fuzzy auto-merge into canonical records.
3. Compare on identical settled matches and identical as-of cutoffs against internal model tracks. Report per-league sample sizes, metrics and confidence intervals.
4. For exact-score use, obtain or reconstruct genuine pre-kickoff Elo snapshots and independently verify the full input chain before running the ported score engine.
5. Do not promote this benchmark to production until data lineage, pre-kickoff evidence, rights and walk-forward results pass review.

## Explicit non-actions
- No changes to the 529-match archive.
- No changes to existing model coefficients or production predictions.
- No merge of external team/player data into internal feature tables.
- No Phase 2 start; Phase 1 remains HOLD.
- No automated schedule.

## Current status
`ADOPTED_AS_EXTERNAL_1X2_BENCHMARK; SCORE_ENGINE_PORTED_AND_UNIT_TESTED; LIVE_LEDGER_AUDIT_PENDING; HISTORICAL_EXACT_SCORE_BACKTEST_BLOCKED_ON_AS_OF_ELO; PRODUCTION_NOT_APPROVED`.
