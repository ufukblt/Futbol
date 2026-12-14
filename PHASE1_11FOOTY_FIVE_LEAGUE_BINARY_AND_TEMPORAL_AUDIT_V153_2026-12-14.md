# V153 — 11footy five-league binary, schema and temporal audit
Audit date: 2026-12-14
Phase 1: ACTIVE / HOLD

## Result
The five league-specific SQLite release assets were downloaded inside a temporary GitHub Actions runner, independently SHA-256 checked against the publisher's GitHub release asset digests, decompressed, opened read-only, and schema/row-count audited.

Successful audit run: https://github.com/ufukblt/Futbol/actions/runs/49347841216
Regression test run: https://github.com/ufukblt/Futbol/actions/runs/49347841313
Release: `11footy-2026-11-10`, published 2026-11-11; all five databases report `built_at=2026-11-10T12:21:18Z`.

| League | Match rows | Shot rows | Shots with xG | 2026/27 fixtures | 2026/27 played matches with shot rows | 2026/27 matches with xG |
|---|---:|---:|---:|---:|---:|---:|
| Premier League | 9,880 | 176,556 | 118,406 | 380 | 100 | 88 |
| La Liga | 9,880 | 174,829 | 111,217 | 380 | 119 | 104 |
| Bundesliga | 7,964 | 149,742 | 97,509 | 306 | 81 | 70 |
| Serie A | 9,661 | 186,972 | 121,160 | 380 | 110 | 93 |
| Ligue 1 | 9,419 | 164,548 | 104,535 | 306 | 90 legitimate played matches with shots; one additional future-scheduled fixture is anomalous | 75 legitimate played matches with xG; one future-scheduled fixture is anomalous |
| **Total** | **46,804** | **852,647** | **552,827** | **1,752** | **500 played matches with shot rows plus one future anomaly** | **430 legitimate played matches with xG plus one future anomaly** |

All five files passed the publisher-digest check. The verified digests are:
- Premier League: `a74e735c01a0f6da9b871ade0031573e212ba7f8be0698b29d240921aea0485f`
- La Liga: `37337e1195a178c6732775551eefa9ef9f875ceb7fd8fa91ac31174655501d49`
- Bundesliga: `0ad4307cf2e143ac47347fd3544f6b1384d7db78f4ad725828b6e4e4c7f037f0`
- Serie A: `bf9179e4ecb44afeea7c434c938730cf5aa714d17286996bafb4ddbe2fcfb09a`
- Ligue 1: `d468fb2366677bf48fbbb7e223d84eb7efb0608cb68a6676b641459befb0027a`

## Data structure and fields
- `shots` includes 852,647 rows; 552,827 tracked shots carry xG and pitch coordinates. Commentary-only shot rows do not have a guaranteed xG/coordinate.
- 2,127 penalty-shot rows in the five-league total.
- 1,715,218 player-match rows, including 994,248 historical starter rows.
- 18,406 team-sheet rows.
- 1,562 absence rows; the presence of `recorded_at` does not by itself establish a complete point-in-time absence history.
- xGA is not a supplied match-level field; it can be derived by summing the opponent's shot xG only after validating team orientation and exclusions.
- Historical xG starts in 2014/15. Earlier seasons contain match/shot event information in some leagues but no shot xG.
- Actual match players/team sheets are historical/post-match records, not a predicted-XI feed or a verified pre-kickoff snapshot archive.
- No opening/closing odds feed is included.

## 2026/27 completeness and recency
The release is a fixed snapshot built 2026-11-10, not a live feed. Latest normal shot-event dates in four leagues are 2026-11-08; latest normal xG-bearing match dates are 2026-10-31. After removing the future-dated PSG–Rennes anomaly, Ligue 1's latest legitimate shot-event match is 2026-11-08 19:45 UTC and its latest legitimate xG-bearing match is 2026-10-31 19:45 UTC, matching the general pattern in the other four leagues. Current-season xG match coverage is partial:
- Premier League 88/100 played matches.
- La Liga 104/119.
- Bundesliga 70/81.
- Serie A 93/110.
- Ligue 1 75/90 after quarantining the future-dated anomaly below.

## Critical temporal anomaly — Ligue 1
The audit found a scheduled future fixture with shot/xG records:
- Match ID: `73744`
- Paris Saint-Germain vs Stade Rennais
- Scheduled kickoff: `2027-03-06T20:00:00Z`
- Status: `scheduled`
- Shot rows: 27
- xG-bearing shot rows: 27
- Summed shot xG: home 0.6286259733, away 0.7820504780

This match is in the future relative to the audit timestamp 2026-12-14, yet contains completed-match shot events and xG. This is an impossible point-in-time state unless the fixture kickoff metadata is wrong; the exact upstream cause is not established. Quarantine this fixture and do not use its shots/xG. Treat the source as temporally imperfect until the publisher explains/corrects the record. This also means the raw season counts cannot be accepted without fixture-level temporal filtering.

## Rights and operational decision
- Repository LICENSE explicitly states CC BY-NC 4.0 and attribution `11footy`.
- The licence permits non-commercial sharing/adaptation with attribution; it does not separately spell out ML/model-training or private betting-model use. No commercial/betting-product permission is inferred.
- Keep training and production activation disabled pending written clarification for the intended use.
- Do not redistribute the raw data. Do not place raw data in public GitHub or Supabase.
- Raw release files were held only in temporary runner storage and deleted at job end. Only a sanitized aggregate report artifact was retained for 14 days. No raw data was committed or uploaded to Supabase.

## Decision
`BINARY_CHECKSUMS_VERIFIED`; `SCHEMA_AND_AGGREGATE_QA_PASSED`; `CURRENT_SEASON_PARTIAL`; `FUTURE_DATED_LIGUE1_SHOT_XG_ANOMALY`; `NOT_INGESTED`; `NOT_APPROVED_FOR_TRAINING_OR_BETTING_OUTPUTS`.

Use only as an isolated, non-commercial historical QA candidate after excluding all future-dated rows and validating fixture-level timing. Keep its xG model separate from XGMind, PitchAPI, OpenPlay, StrikerAPI, Understat and StatsBomb. Do not alter model coefficients or treat historical shots as same-match pre-kickoff features.

## Phase 1 impact
11footy provides a successfully downloaded and checksum-verified five-league historical shot-xG dataset, but it does not clear the model-training/betting rights gate, is stale for current 2026/27 use, and contains at least one impossible future-dated shot/xG fixture. Phase 1 remains OPEN; Phase 2 remains CLOSED.
