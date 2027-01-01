# V74 OpenPlay Five-League Coverage Audit
Date: 2027-01-02 (Europe/Istanbul, UTC+3)
Status: DOCUMENTED_COVERAGE — RAW_FILE_VERIFICATION_UNAVAILABLE

## README-declared league coverage
The OpenPlay README reports these five domestic leagues for seasons 2014/15 through 2025/26:

| League | Matches played | With events | Coverage |
|---|---:|---:|---:|
| Premier League | 4,560 | 4,556 | 99.91% |
| La Liga | 4,560 | 4,559 | 99.98% |
| Serie A | 4,561 | 4,549 | 99.74% |
| Bundesliga | 3,672 | 3,670 | 99.95% |
| Ligue 1 | 4,236 | 4,229 | 99.83% |

These are publisher-declared figures, not independently recomputed from Parquet assets.

## Release-wide declared inventory
README declares 26,536 matches with events and 41.6 million events across all listed competitions. It lists 125 competition-season event files, approximately 700,000 shots, 1.07 million lineup rows, about 780,000 player-match-stat rows, 53,094 team-match-stat rows, 20,782 players and 422 teams. These are release-wide totals, not five-league-only totals.

The README also identifies 39 matches without event data and 58 matches with known data issues (partial events, incomplete lineup, or event/official-score disagreement). It says these are listed in `known_gaps.csv` and `data_issues.csv`; those files were not available in the reviewed repository tree.

## Missing independent checks
The actual Parquet assets were not retrieved, so the following remain UNVERIFIED:
- season-by-season match counts and missing matches per league;
- unique teams and players per league;
- shots/events and xG-bearing shots per league;
- xG missingness rates and xG range checks;
- team/player identity consistency and duplicate event rates;
- whether 2025/26 data is complete in the downloadable assets.

The data dictionary describes match, event, lineup, player, team and shot tables. It states that the `matches` table has 26,547 rows, while the README summary reports 26,536 matches with events; this difference needs reconciliation against actual release files.

## Decision
Coverage is promising on paper, but cannot be promoted to independently verified coverage until exact release assets, checksums and per-league row counts are available. 2026/27 is explicitly not included; the README describes a snapshot through 2025/26, not a live feed.
