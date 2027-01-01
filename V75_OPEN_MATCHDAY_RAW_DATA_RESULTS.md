# V75 Open-Matchday Five-League Raw CSV Test Results
Date of audit: 2027-01-02 (Europe/Istanbul, UTC+3)
Upstream ref: 50636d7ac71b48885728c395d62ecc861f0c5164
Repository: https://github.com/oladeeayo/open-matchday
Method: GitHub fetch_file content, parsed as RFC4180 CSV in the audit runtime. This is independent structural validation of the fetched text, not a byte-level download/hash test.

## Results

| League | Rows | Composite duplicates | Missing date/home/away | Invalid score | FT result mismatch | Home xG filled / rows | Paired xG matches |
|---|---:|---:|---:|---:|---:|---:|---:|
| Premier League | 180 | 0 | 0 / 0 / 0 | 0 | 0 | 16 / 180 | 16 |
| La Liga | 172 | 0 | 0 / 0 / 0 | 0 | 0 | 7 / 172 | 7 |
| Bundesliga | 126 | 0 | 0 / 0 / 0 | 0 | 0 | 5 / 126 | 5 |
| Serie A | 160 | 0 | 0 / 0 / 0 | 0 | 0 | 8 / 160 | 8 |
| Ligue 1 | 126 | 0 | 0 / 0 / 0 | 0 | 0 | 0 / 126 | 0 |
| **Total** | **764** | **0** | **0 / 0 / 0** | **0** | **0** | **36 / 764** | **36** |

Paired xG coverage is 36/764 = 4.71%. Both home_xg and away_xg were populated together for these 36 rows. The other 728 rows have no paired xG. xGOT and xA follow the same coverage pattern in this snapshot.

## Numeric checks
All non-empty xG, xGOT and xA values in these five files parsed as finite numbers. No negative values or values above 10 were observed. Observed xG ranges:
- Premier League home: 0.14–3.92; away: 0.32–3.49.
- La Liga home: 0.87–3.97; away: 0.20–2.27.
- Bundesliga home: 0.93–2.68; away: 0.53–2.43.
- Serie A home: 0.27–3.68; away: 0.92–2.81.
- Ligue 1: no non-empty xG.

## Source provenance and coverage warning
The source field was uniform within each league file in this snapshot: Premier League, La Liga, Serie A and Ligue 1 rows were labelled fixturedl; Bundesliga rows were labelled openligadb. This conflicts with any assumption that the file is a uniformly sourced Opta/FotMob xG dataset. The repository README separately describes enrichment from FotMob and Flashscore, but the results row's source field does not identify the source of each enriched xG field. Provider-level xG provenance remains UNKNOWN.

## Key and integrity limitations
- The tested duplicate key was (date, home, away); it is not a canonical immutable match ID.
- All five files had date, home and away present on every row.
- All 764 rows had time and ft_result present.
- No score/result consistency mismatch was found.
- Penalty, non-penalty, shootout and own-goal xG cannot be separated or validated from these aggregate result CSVs.
- These files do not contain shot-level xG.
- The GitHub blob IDs are Git object IDs, not SHA-256 checksums of original downloaded bytes. Actual-byte SHA-256 remains unverified.

## Reproducibility
Added scripts/audit_open_matchday.py. It downloads a pinned immutable upstream commit, calculates SHA-256 over the actual response bytes locally, records byte length and per-file UTC/Istanbul retrieval time, parses CSV, and emits a JSON summary. It does not persist raw files. The script was committed but not executed in the connected environment; the table above comes from a separate live GitHub content parse during this audit.

## Decision
Structural score/match-row checks: PASS for this snapshot.
xG coverage sufficiency for a five-league xG model: FAIL.
Source-level xG provenance: UNVERIFIED.
Rights for this project's betting-model use: PROHIBITED by the dataset's non-commercial-only terms unless separate upstream permissions are obtained.
Pre-match eligibility: NOT ESTABLISHED by these post-match result rows.
