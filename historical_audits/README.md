# 11footy 2026/27 five-league coverage audit

Source database: 11footy `VDF 1`, release snapshot timestamp `2026-11-10T12:21:18Z`.
License: CC BY-NC 4.0; attribution required; non-commercial use only.

The CSV reports the five top-flight leagues' completed matches through 2026-11-08 only. It is an audit of the archived snapshot, not a live feed and not a current injury/lineup status source.

| League | Played | Matches with shot xG | xG shots | Match player rows present | Team sheets present |
|---|---:|---:|---:|---:|---:|
| Premier League | 100 | 88 | 2,402 | 100 | 100 |
| La Liga | 119 | 104 | 2,825 | 119 | 119 |
| Bundesliga | 81 | 70 | 2,142 | 81 | 81 |
| Serie A | 110 | 93 | 2,707 | 110 | 110 |
| Ligue 1 | 90 | 75 | 2,002 | 90 | 90 |
| **Total** | **500** | **430** | **12,078** | **500** | **500** |

Interpretation:
- xG exists for at least one shot in 430/500 matches (86.0%); 70 matches have no xG shot rows in this snapshot.
- Historical player and team-sheet rows exist for all 500 played matches. This means historical match lineup coverage, not confirmed future lineups.
- No absence/injury data is treated as current unless its recorded timestamp is before the forecast cutoff and independently validated.
- This report must not be used to fill missing xG by estimation or to retroactively alter frozen forecasts.

Attribution: 11footy dataset, https://github.com/fm-devlab/11footy-dataset, CC BY-NC 4.0.


## Supplemental result audit — 2026-12-13

A separate, user-supplied Mackolik screenshot transcription is stored in
[`mackolik_2026-12-13_results_screenshot.csv`](mackolik_2026-12-13_results_screenshot.csv).

- 19 final scores across the Premier League (5), La Liga (4), Bundesliga (3), Serie A (4), and Ligue 1 (3).
- Red-card team labels are retained in a separate field where visible.
- Provenance is explicitly marked `user_supplied_screenshot`; these rows are not represented as independently provider-verified.
- This supplemental file is for result-history/audit use only. It does not populate xG, shots, lineups, injuries, odds, or pre-match forecast inputs, and it must not modify frozen forecasts.
- The screenshot did not show the Türkiye 1. Lig match rows, so no Turkish second-tier results were added.
