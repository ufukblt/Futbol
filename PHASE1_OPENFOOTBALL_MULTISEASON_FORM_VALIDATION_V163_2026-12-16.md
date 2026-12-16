# Phase 1 — Five-league multi-season historical Form validation (V163)

Date: 2026-12-16  
Repository: `ufukblt/Futbol`  
Status: `HISTORICAL_FORM_COHORT_PASS`; Phase 1 overall remains `OPEN / HOLD`.

## Scope and implementation

- Pinned OpenFootball score archives for all five target leagues.
- Seasons: 2014/15 through 2025/26 inclusive (12 seasons).
- 60 source files (5 leagues × 12 seasons).
- Every upstream file is SHA-256 hashed; normalized CSV is also SHA-256 hashed.
- Duplicate canonical match keys are rejected.
- Parser supports both historical `home v away score` and newer `home score away` layouts, including match rows without repeated kickoff-time prefixes.
- Exact completed-match counts are enforced for every league-season. Any missing or under-parsed source file fails closed.
- Ligue 1 2019/20 is explicitly handled as a shortened completed season: 279 matches played although the source header lists 306 scheduled matches.
- Form validation uses a linear chronological pass and contiguous date-cluster partitioning. All matches on a calendar date remain in the same window.
- Raw cohort, manifest, and validation JSON are retained as a GitHub Actions artifact for 14 days. No raw rows were committed to the repository.

## Verified collection counts

| League | Completed results |
|---|---:|
| Premier League | 4,560 |
| La Liga | 4,560 |
| Bundesliga | 3,672 |
| Serie A | 4,560 |
| Ligue 1 | 4,237 |
| **Total** | **21,589** |

All 60/60 league-season files passed exact expected completed-match counts. All 12 Bundesliga seasons contain exactly 306 parsed results (3,672 total).

Ligue 1 2019/20 contains 279 completed matches because the season was terminated early; 2023/24 onward contains 306-match seasons after the league moved to 18 teams.

## Source pins

| League | Repository | Pinned commit |
|---|---|---|
| Premier League | `openfootball/england` | `6e4993ec11ef5f5951ad0d6406f2c98eafa57c34` |
| La Liga | `openfootball/espana` | `2a585f770010c88d2bd9875f7ab9ecbcf8a9d5dd` |
| Bundesliga | `openfootball/deutschland` | `c34532ab6950aa0089ef1c736ffdb8c818c3356f` |
| Serie A | `openfootball/italy` | `a2397b0ffd9cbbb609c77950f9e496de28f4db99` |
| Ligue 1 | `openfootball/europe` | `63df627f3c87ce71708f016522ea236cf74332c3` |

Normalized CSV SHA-256:

`4da4ffdc134b0d609785180da7b7f29cd56b62d12da20622b923d549d5104b25`

Per-file hashes, byte counts, source-declared scheduled counts, and expected completed counts are recorded in the CI artifact manifest.

## Three chronological date-cluster windows

Form predictions scored: 21,042 of 21,589 results. Initial matches without sufficient strictly prior team history are not scored.

| League | Window 1 | Window 2 | Window 3 | Same-day split |
|---|---:|---:|---:|---|
| Premier League | 1,479 | 1,477 | 1,479 | No |
| La Liga | 1,485 | 1,486 | 1,487 | No |
| Bundesliga | 1,193 | 1,195 | 1,193 | No |
| Serie A | 1,477 | 1,476 | 1,479 | No |
| Ligue 1 | 1,380 | 1,380 | 1,376 | No |

All 15 league-window counts exceed the 20-match minimum.

### Bundesliga window ranges and Form metrics

| Window | Date range | Matches | Log loss | Brier | 1X2 accuracy | Exact score | Top-3 score | Within 1 goal |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | 2014-09-19 – 2018-08-25 | 1,193 | 1.258666 | 0.744698 | 39.98% | 8.47% | 22.72% | 47.78% |
| 2 | 2018-08-26 – 2022-08-06 | 1,195 | 1.204588 | 0.706193 | 44.77% | 9.46% | 21.26% | 46.53% |
| 3 | 2022-08-07 – 2026-05-16 | 1,193 | 1.201676 | 0.706078 | 45.85% | 7.63% | 19.28% | 44.93% |

Bundesliga Form-scored rows: 3,581. The difference from 3,672 collected results is the initial history warm-up period; those fixtures are not fabricated or scored without sufficient prior matches.

## CI evidence

- Multi-season parser, collection, and Form validation: https://github.com/ufukblt/Futbol/actions/runs/49903479332
- Artifact (CSV + manifest + validation JSON; 14-day retention): https://github.com/ufukblt/Futbol/actions/runs/49903479332/artifacts/17047357667
- Exact 60-file season completeness gate and rerun: https://github.com/ufukblt/Futbol/actions/runs/49904147632
- Latest completeness-gated artifact: https://github.com/ufukblt/Futbol/actions/runs/49904147632/artifacts/17049690490
- Merged implementation PRs: https://github.com/ufukblt/Futbol/pull/20 and https://github.com/ufukblt/Futbol/pull/21

## Interpretation and limits

This closes the historical **Form-only** results coverage gap for Bundesliga and the other four leagues.

It does **not**:
- validate xG or Harman historical performance;
- establish point-in-time availability of xG or other pre-match features;
- validate predicted/confirmed lineups, injuries, odds, referees, or card data;
- count retrospective matches as prospective immutable forecast locks;
- promote a model or change any coefficients;
- close Phase 1 overall.

The canonical workbook, 529-match archive, existing forecast locks, post-match audits, and model coefficients were not modified. Phase 1 remains `OPEN / HOLD`; Phase 2 remains closed.
