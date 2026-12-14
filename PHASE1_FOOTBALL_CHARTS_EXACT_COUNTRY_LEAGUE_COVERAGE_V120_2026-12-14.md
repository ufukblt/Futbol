# V120 — Football Charts exact country+league coverage audit (2026-12-14)

## Scope and method
- Input: official Football Charts xG coverage CSV downloaded by GitHub Actions run 49286840052.
- CSV URL: https://www.football-charts.com/xg-data/coverage.csv
- Counted date: 2026-12-13.
- CSV rows: 949; columns: 11.
- CSV SHA-256: 594c9810ca33bf525918d18e24df119904e7c6683c0e74568bc11cd7af06685c
- Critical correction: filter by exact country AND exact league label. League-name-only matching contaminates the five-league coverage with unrelated competitions sharing names.

## Exact target competition rows

Counts are provider-reported results / both-team-xG / closing-1X2 / both-team-xG-and-closing-1X2.

### England — Premier League
| Season | Results | Both xG | Closing 1X2 | Both xG + closing 1X2 |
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
| Season | Results | Both xG | Closing 1X2 | Both xG + closing 1X2 |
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
| Season | Results | Both xG | Closing 1X2 | Both xG + closing 1X2 |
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
| Season | Results | Both xG | Closing 1X2 | Both xG + closing 1X2 |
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
| Season | Results | Both xG | Closing 1X2 | Both xG + closing 1X2 |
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

## Interpretation and limitations
- The CSV omits 2019-2020 for these target competitions; do not infer zero coverage or invent missing rows.
- Counts are provider's reported coverage, not independent match-by-match validation.
- The current 2026-2027 counts are snapshots as counted 2026-12-13, not full-season totals.
- Football Charts xG is team/match-level; this file does not establish shot-level xG.
- Provider licensing and use rights must be evaluated separately from data availability and remain subject to the applicable plan and written clarification for commercial model training or betting-related use.

## OpenPlay retrieval status
- GitHub Actions run 49286840052 completed successfully as a workflow, but the audit summary reports OpenPlay status BLOCKED with HTTP 404.
- Therefore no OpenPlay data files or publisher checksums were verified by this run.
- Do not treat workflow success as successful OpenPlay retrieval.
- Next action: bypass the package reader for diagnosis; verify the exact release endpoint and asset URLs independently, then download only after HTTP status and publisher SHA-256 are confirmed.

## Evidence
- GitHub Actions run: https://github.com/ufukblt/Futbol/actions/runs/49286840052
- Workflow artifact ID: 16748779981 (expires 2026-12-28)
- Official coverage CSV: https://www.football-charts.com/xg-data/coverage.csv
- Official xG coverage page: https://www.football-charts.com/xg-data
