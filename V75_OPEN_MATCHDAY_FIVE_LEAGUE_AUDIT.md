# V75 Open-Matchday Five-League Source Audit
Date: 2027-01-02 (Europe/Istanbul, UTC+3)
Status: VERIFIED REPOSITORY/DOCUMENTATION; RIGHTS AND PIT UNVERIFIED

## Repository and current activity
Repository: https://github.com/oladeeayo/open-matchday
GitHub API confirms it is public, default branch master, pushed_at 2027-01-01T06:18:44Z (09:18:44 Istanbul). The repository metadata has no recognized SPDX license. The README and DISCLAIMER.md are the controlling repository statements reviewed here.

## Five-league file existence
GitHub contents API returned each of these five current-season CSV files:
- data/ENG_1_premier-league/results_2627.csv
- data/ESP_1_la-liga/results_2627.csv
- data/GER_1_bundesliga/results_2627.csv
- data/ITA_1_serie-a/results_2627.csv
- data/FRA_1_ligue-1/results_2627.csv

The corresponding Git blob SHAs are Git object identifiers, not SHA-256 checksums of downloaded file bytes. The CSV headers and initial rows were inspected. All show common result/statistics columns, including home_xg and away_xg, but inspected initial rows contain blank xG values. This is consistent with the README saying enriched fields are rolling out; it does not establish xG completeness.

## Important schema and timing risks
- The data dictionary says results rows have no match ID; joins rely on date/home/away and names can vary by provider.
- The data dictionary says date is UTC, but time uses a fixed CET-1 (UTC+1) convention and summer fixtures may be one hour off local time.
- The README says the build refreshes daily at 00:00 UTC. This is a refresh cadence, not a per-record source-observation timestamp.
- The results file is post-match data (played matches); fixtures file contains upcoming matches without scores/stats.
- No immutable historical daily snapshots or per-row first-seen timestamps were established in this audit.
- README identifies source aggregation from OpenLigaDB, fixturedownload, ESPN, football-data.co.uk and Soccerway, with enrichment from ESPN, FotMob and Flashscore. Upstream provider terms remain applicable.

## License and upstream rights
DISCLAIMER.md states the compilation is for informational, research, educational and non-commercial use; prohibits selling/licensing/sub-licensing or charging for access; and states upstream provider terms apply. It summarizes football-data.co.uk and ESPN as personal non-commercial, and identifies third-party data rights concerns. No standalone LICENSE file was found at the queried path. No permission for commercial use or redistribution was established.

The user's intended betting-model use must not be assumed permitted merely because the CSV files are publicly downloadable. Obtain rights clarification and review upstream terms before model use. Treat as RIGHTS_UNVERIFIED for this project until cleared.

## Decision
Do not use as production model input or a pre-match lock source yet. It may be useful as a research candidate for fixture/result cross-checking after rights review, but the lack of stable match IDs, mixed providers, uncertain rights and absent PIT evidence make it unsuitable for direct ingestion now.

## Evidence links
- README: https://github.com/oladeeayo/open-matchday/blob/master/README.md
- Disclaimer: https://github.com/oladeeayo/open-matchday/blob/master/DISCLAIMER.md
- Data dictionary: https://github.com/oladeeayo/open-matchday/blob/master/DATA_DICTIONARY.md
- League index: https://github.com/oladeeayo/open-matchday/blob/master/LEAGUE_INDEX.md
