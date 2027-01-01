# V75 OpenPlay Raw Data Quality
Date: 2027-01-02 (Europe/Istanbul, UTC+3)
Status: UNVERIFIED — source data bytes unavailable

## New package inspection
The public openplay-py client confirms that the intended data release is expected to contain checksums.json and Parquet tables. The package offers matches, events, shots, lineups, player/team statistics, coverage_report(), known_gaps() and data_issues().

The actual data release could not be retrieved. No raw Parquet data was available for independent testing.

## Tests required when lawful files become available
- Match key uniqueness, season/competition counts, kickoff and team identity consistency.
- Shot key uniqueness, xG null/range/finite checks, penalties, shootouts and own-goal handling.
- Event ID plus event_id_sub uniqueness and event-to-shot mapping.
- Player/team/lineup identity integrity.
- Shot-to-match and team/player xG reconciliation.
- Per-league and per-season missingness and duplicate rates.

No publisher-declared count is treated as a test result. All actual raw-value tests remain UNVERIFIED.
