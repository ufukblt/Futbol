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
- Verify each `lockedOn` snapshot file's GitHub commit timestamp via the read-only GitHub API, then require the commit timestamp to be strictly earlier than kickoff. Same-day locks are not accepted on date-only evidence.
- Reconcile final score with result and reported correct flag before scoring.
- Calculate 1X2 top-pick accuracy, multiclass Brier score and log loss, including league-level breakdowns and Wilson confidence intervals.
- Keep raw snapshots and audit reports in local run output; do not upload provider data to Supabase or public repository.

## Source-model findings
- Match engine: ClubElo rating → expected goals → Dixon-Coles correction (rho -0.13) → 0–5+ score grid.
- Constants: home advantage +65 Elo; expected-goal mapping 1.35 + Elo difference / 400, clipped to 0.3–3.5.
- Public prediction ledger provides 1X2 probabilities, lock date, teams, kickoff and final result; it does not provide per-score probabilities or expected goals for each match.
- Public code's league roster file contains API-Football team IDs and logos. Its build pipeline attempts API-Football refresh but retains prior snapshots when the key is absent or refresh fails. Current data freshness and roster completeness must therefore be audited rather than assumed.
- The public repository's `data/portal.json` snapshot inspected in this audit has `asOf=2026-09-09T08:21:20Z`; it is stale relative to 2026-12-27 and cannot support current lineups/injuries.
- `scripts/fetch-fixtures.mjs` requires an API-Football key, and the package's `prebuild` script does not invoke this fixture refresh script. The checked-in `data/fixtures-2026.json` therefore needs its own freshness audit before live use.
- The source's `fetch-results-free.mjs` uses football-data.co.uk CSVs and fuzzy team matching plus nearest-date fixture mapping. This can be useful to understand its pipeline, but we will not ingest that upstream data into our model because its AI/data-training rights are not cleared under our project rules.
- Public ClubElo file is a current snapshot, not a historical as-of rating for each match. Never use today's Elo ratings to backtest old matches; that would introduce look-ahead bias.
- Preliminary independent row-level scan of the public GitHub ledger `public/data/predictions.csv` (repository commit `ec5e86105fba418b4c01809f12d13604c3ab1743`, updated 2026-12-26): 480 rows, 442 settled, 38 pending; 224/442 correct (50.68%), multiclass Brier 0.60149, log loss 1.00891. This reproduces the published headline, but the automated all-date snapshot-commit verification workflow has not yet been run.
- Preliminary per-league results from those 442 settled rows: Premier League 44/100 (44.00%; Brier 0.64817, log loss 1.07156); La Liga 55/108 (50.93%; 0.56990, 0.96422); Bundesliga 38/72 (52.78%; 0.59740, 1.00010); Serie A 52/90 (57.78%; 0.56037, 0.95128); Ligue 1 35/72 (48.61%; 0.63956, 1.06978). Wilson 95% intervals are wide: overall 46.03–55.31%; per league PL 34.67–53.77%, La Liga 41.63–60.16%, Bundesliga 41.40–63.87%, Serie A 47.46–67.46%, Ligue 1 37.43–59.93%. Treat per-league differences as descriptive, not proven.
- The 2026-12-26 snapshot was committed at 10:32:21 UTC; the earliest match in that snapshot kicked off at 12:30 UTC. This verifies that day's same-day locks. The automated audit will check all 36 lock dates individually.
- The repository's club backtest artifact (generated 2026-08-17) reports 3,362 matches over seasons 2023–2025: model accuracy 50.98%, Brier 0.6006, log loss 1.0048; closing-market benchmark on 5,256 matches: accuracy 54.0%, Brier 0.5743, log loss 0.966. The sample excludes teams outside the current top-five rosters, so promoted/relegated teams are under-represented. This indicates the model is a useful transparent baseline, not a demonstrated market-beating predictor.
- The international World Cup backtest (913 matches, 763 evaluated) is a different population and must not be used as evidence of club-league performance.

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

A manual-only GitHub Actions workflow is included; it requires no sports-data API key and runs the unit tests plus ledger audit. It uses the standard read-only GitHub workflow token to verify the commit timestamp for each dated snapshot, then uploads a 30-day audit artifact. No schedule is configured.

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
`ADOPTED_AS_EXTERNAL_1X2_BENCHMARK; PUBLIC_LEDGER_PRELIMINARY_SCAN_COMPLETE_480_ROWS_442_SETTLED; SCORE_ENGINE_PORTED; UNIT_TESTS_ADDED; MANUAL_COMMIT_TIMESTAMP_AUDIT_PENDING; HISTORICAL_EXACT_SCORE_BACKTEST_BLOCKED_ON_AS_OF_ELO; PRODUCTION_NOT_APPROVED`.


## Date-locked Elo → Dixon-Coles exact-score reconstruction (2026-12-27)

A separate reproducible backtest was added in `scripts/the_open_model_elo_backtest.py`. It downloads the dated snapshot corresponding to each row's `lockedOn` date, requires `generatedAt` to be strictly before kickoff, and accepts team ratings only by exact normalized team-name matching within the same league. No fuzzy aliases are inferred.

- 36/36 dated snapshot files loaded; no snapshot errors.
- 442/442 settled matches evaluated; 0 rejected or unmatched.
- Exact-score metrics cover 411 matches; 31 matches with either side scoring 5+ are excluded from exact-score scoring because the published grid merges all 5+ goals into a single bucket.
- Overall: top-1 exact 12.65%; top-3 exact 29.93%; top-5 exact 44.77%; scoreline log loss 2.9542.
- Within-one-goal accuracy: 64.48% on 411 matches where both the actual score and top predicted grid cell are exact (not a 5+ bucket).
- Goal MAE: home 1.047; away 0.961 (442 matches).

| League | N | Exact N | Top-1 | Top-3 | Top-5 | Within one goal |
|---|---:|---:|---:|---:|---:|---:|
| Premier League | 100 | 97 | 11.34% | 28.87% | 42.27% | 67.01% |
| La Liga | 108 | 97 | 16.49% | 31.96% | 49.48% | 63.92% |
| Bundesliga | 72 | 63 | 7.94% | 23.81% | 36.51% | 50.79% |
| Serie A | 90 | 85 | 11.76% | 31.76% | 45.88% | 64.71% |
| Ligue 1 | 72 | 69 | 14.49% | 31.88% | 47.83% | 73.91% |

These are baseline descriptive metrics, not evidence of superiority to our internal models or betting markets. No internal archive/model was read or changed. The 5+ bucket is never scored as an exact 5-goal result. The complete JSON report is attached to GitHub Actions run 52015264704 (artifact ID see run artifact).
