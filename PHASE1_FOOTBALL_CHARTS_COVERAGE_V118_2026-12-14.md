# V118 — Football Charts five-league season coverage verification

Audit date: 2026-12-14 UTC  
Coverage CSV counted date: 2026-12-13

## Retrieval and integrity

- GitHub Actions run: `49285055509` — success; job `151637436545`.
- Official page: https://www.football-charts.com/xg-data
- CSV: https://www.football-charts.com/xg-data/coverage.csv
- CSV rows: 949; bytes: 64,844.
- CSV SHA-256: `594c9810ca33bf525918d18e24df119904e7c6683c0e74568bc11cd7af06685c`.
- Columns parsed: counted_date, country, league, league_code, season, current_at_count, results, both_xg, closing_1x2, both_xg_and_closing_1x2, missing_either_xg.

## Exact five-league coverage

Counts below are provider-published counts. They are not independent match-level validation.

### England — Premier League

| Season | Results | Both-team xG | Closing 1X2 | xG + closing 1X2 |
|---|---:|---:|---:|---:|
| 2015-2016 | 380 | 0 | 0 | 0 |
| 2016-2017 | 380 | 0 | 0 | 0 |
| 2017-2018 | 380 | 0 | 0 | 0 |
| 2018-2019 | 380 | 0 | 0 | 0 |
| 2020-2021 | 380 | 0 | 380 | 0 |
| 2021-2022 | 380 | 0 | 380 | 0 |
| 2022-2023 | 380 | 380 | 380 | 380 |
| 2023-2024 | 380 | 380 | 380 | 380 |
| 2024-2025 | 380 | 380 | 380 | 380 |
| 2025-2026 | 380 | 380 | 380 | 380 |
| 2026-2027 | 144 | 144 | 144 | 144 |

### Spain — LaLiga

| Season | Results | Both-team xG | Closing 1X2 | xG + closing 1X2 |
|---|---:|---:|---:|---:|
| 2015-2016 | 380 | 0 | 0 | 0 |
| 2016-2017 | 380 | 0 | 0 | 0 |
| 2017-2018 | 380 | 0 | 0 | 0 |
| 2018-2019 | 380 | 0 | 0 | 0 |
| 2020-2021 | 380 | 0 | 380 | 0 |
| 2021-2022 | 380 | 0 | 380 | 0 |
| 2022-2023 | 380 | 380 | 380 | 380 |
| 2023-2024 | 380 | 380 | 379 | 379 |
| 2024-2025 | 380 | 380 | 380 | 380 |
| 2025-2026 | 380 | 380 | 380 | 380 |
| 2026-2027 | 157 | 157 | 157 | 157 |

### Germany — Bundesliga

| Season | Results | Both-team xG | Closing 1X2 | xG + closing 1X2 |
|---|---:|---:|---:|---:|
| 2015-2016 | 306 | 0 | 0 | 0 |
| 2016-2017 | 306 | 0 | 0 | 0 |
| 2017-2018 | 306 | 0 | 0 | 0 |
| 2018-2019 | 308 | 0 | 0 | 0 |
| 2020-2021 | 306 | 0 | 306 | 0 |
| 2021-2022 | 306 | 0 | 306 | 0 |
| 2022-2023 | 306 | 306 | 306 | 306 |
| 2023-2024 | 306 | 306 | 306 | 306 |
| 2024-2025 | 306 | 306 | 306 | 306 |
| 2025-2026 | 308 | 306 | 308 | 306 |
| 2026-2027 | 114 | 114 | 114 | 114 |

### Italy — Serie A

| Season | Results | Both-team xG | Closing 1X2 | xG + closing 1X2 |
|---|---:|---:|---:|---:|
| 2015-2016 | 380 | 0 | 0 | 0 |
| 2016-2017 | 380 | 0 | 0 | 0 |
| 2017-2018 | 380 | 0 | 0 | 0 |
| 2018-2019 | 380 | 0 | 0 | 0 |
| 2020-2021 | 380 | 0 | 380 | 0 |
| 2021-2022 | 380 | 0 | 380 | 0 |
| 2022-2023 | 380 | 380 | 380 | 380 |
| 2023-2024 | 380 | 380 | 380 | 380 |
| 2024-2025 | 380 | 379 | 380 | 379 |
| 2025-2026 | 380 | 380 | 380 | 380 |
| 2026-2027 | 144 | 144 | 144 | 144 |

### France — Ligue 1

| Season | Results | Both-team xG | Closing 1X2 | xG + closing 1X2 |
|---|---:|---:|---:|---:|
| 2015-2016 | 380 | 0 | 0 | 0 |
| 2016-2017 | 380 | 0 | 0 | 0 |
| 2017-2018 | 380 | 0 | 0 | 0 |
| 2018-2019 | 380 | 0 | 0 | 0 |
| 2020-2021 | 380 | 0 | 380 | 0 |
| 2021-2022 | 380 | 0 | 380 | 0 |
| 2022-2023 | 380 | 380 | 380 | 380 |
| 2023-2024 | 306 | 306 | 306 | 306 |
| 2024-2025 | 306 | 306 | 306 | 306 |
| 2025-2026 | 310 | 305 | 310 | 305 |
| 2026-2027 | 123 | 123 | 123 | 123 |

## Assessment

1. All five competitions have rows for 2015/16–2018/19, 2020/21–2021/22, and 2022/23–2026/27. The 2019/20 season is absent; do not interpolate it.
2. Both-team xG begins in 2022/23 for all five leagues. It is unavailable in the listed 2015/16–2021/22 seasons. 2022/23–2025/26 is mostly complete, with exceptions shown above.
3. The current 2026/27 season has partial results and both-team xG for all five leagues, as counted 2026-12-13. Refresh before match-day use.
4. Closing 1X2 coverage begins in 2020/21. This is not opening odds or an odds time series.
5. Provider documentation says these are team-level match xG figures: no shot-by-shot xG, shot maps, or player xG. Provider models may vary by league.
6. Historical per-match xG/stat columns require paid access. Free access gives current and previous season base results/fixtures/table with 200 requests/day. Personal/academic modelling and commercial API plans are listed separately. These descriptions do not conclusively settle betting-product use, retention, derivative model training, or raw redistribution. Obtain written confirmation before production use.
7. This audit proves the public coverage CSV was downloaded and parsed. It does not prove match-level xG payloads were downloaded, point-in-time captured, independently validated, or licensed for our intended use.

## Decision for Phase 1

- Eligible as a coverage-backed candidate for team-level xG, results, and closing odds after rights review and paid-tier access decision.
- Not a shot-level xG source. Keep separate from XGMind, PitchAPI, StatsBomb, OpenPlay, and other providers.
- Capture prospective UTC snapshots with request parameters, provider match ID, kickoff, raw-response SHA-256, schema/version, and observed timestamp. Never backdate.
- Do not merge its xG into the canonical model until five-league sample reconciliation, missingness, source-vintage, and independent calibration tests pass.

## OpenPlay status from same run

- OpenPlay retrieval: `BLOCKED`; reader returned HTTP 404. No asset hash verification or ingest was achieved. Keep OpenPlay historical table at zero rows until supported asset retrieval succeeds.

## Source references

- https://www.football-charts.com/xg-data
- https://www.football-charts.com/csv-downloads
- https://www.football-charts.com/developers
- https://github.com/nlbair/openplay-py/releases
- https://pypi.org/project/openplay/0.1.0/
