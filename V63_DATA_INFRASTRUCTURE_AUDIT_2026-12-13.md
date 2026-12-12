# V63 data infrastructure audit — 2026-12-13

## Scope and safety
- Audited the current `main` source-quality report generated at `2026-12-12T22:05:21Z`, adapter manifest, source collectors, source registry and GitHub Actions.
- This is a source/coverage audit, not a model release.
- No coefficients, canonical workbook rows, historical labels or forecast results were changed.
- New work remains isolated on `v63-prospective-lock-readiness`; draft PR #2 only.
- Existing V40/V59/V60/V61/V62 work remains preserved on main.

## Latest measured five-league coverage
Adapter manifest:
- 1,752 Open-Matchday fixtures: Premier League 380, La Liga 380, Bundesliga 306, Serie A 380, Ligue 1 306.
- 90 fixtures reconciled to ESPN; 1,662 not reconciled in the current ESPN comparison window. This is a cross-source linkage count, not a statement that the other fixtures do not exist.
- 11,126 normalized observation rows; source-quality report reports 0 orphan observations and 0 missing/invalid observation timestamps.
- No fuzzy joins are performed. Provider IDs remain separate.

Detailed match statistics exist only on a subset of played matches. The percentages below are based on the whole league fixture denominator, not just the subset of rows carrying statistics:
| League | League fixtures | Matches with shots/corners/cards | Coverage of league fixtures |
|---|---:|---:|---:|
| Premier League | 380 | 140 | 36.8% |
| La Liga | 380 | 151 | 39.7% |
| Bundesliga | 306 | 108 | 35.3% |
| Serie A | 380 | 140 | 36.8% |
| Ligue 1 | 306 | 117 | 38.2% |

Within those populated-stat rows, the source-quality report measures 98.69–100% field presence for shots, shots on target, corners, fouls and cards. Do not misreport that as 98–100% coverage of all league fixtures.

The following are still 0% populated / UNKNOWN in the measured normalized observations:
- xG and xGA;
- big chances;
- confirmed and probable lineups;
- injuries and suspensions;
- odds and odds movement.
Referee identity/assignments are not verified in the current source-quality report. Do not fill these from guesses.

## Source register decisions

### Accepted for limited use
1. **OpenFootball football.json — CC0/public domain**
   - Independent fixtures/results cross-check for all five leagues.
   - It has 2026/27 files and the project states latest JSON mirrors are updated daily; upstream Football.TXT inputs are not guaranteed to update daily.
   - No shots, corners, xG, lineups, absences, odds or referee data.
   - Added the collector on this V63 branch only. It writes timestamped snapshots and SHA-256; it does not overwrite canonical records.

2. **Open-Matchday — free, attribution, non-commercial compilation**
   - Useful for 2026/27 fixtures/results and partial match stats, including shots, shots on target, corners, fouls and cards.
   - No xG, lineups, injuries, odds or play-by-play.
   - Its README says detailed stats coverage is uneven and the compilation is for informational/non-commercial use; underlying provider rights still apply.
   - Keep only for private non-commercial research unless redistribution/provider rights are separately cleared. Do not treat raw source snapshots in a public repository as automatically cleared.

3. **StatsBomb Open Data — selected historical research**
   - Public JSON for selected competitions/seasons, including event streams, lineups and selected 360 data. Research outputs require attribution to StatsBomb and logo use.
   - Current competition index contains selected seasons only: Premier League 2015/16 and 2003/04; La Liga 2004/05–2020/21 (selected seasons); Bundesliga 2015/16 and 2023/24; Serie A 2015/16 and 1986/87; Ligue 1 2015/16 and 2021/22–2022/23.
   - Not a complete 2026/27 five-league feed. Historical model research only.

4. **XGMind — CC BY 4.0, delayed historical dataset**
   - Keep separate from all other xG providers. The recorded source register says 30-day lag.
   - Not suitable as fresh matchday xG. Exact match/date/team/score reconciliation and attribution remain required before any research import.

### Excluded from automated production ingestion
5. **11footy — CC BY-NC 4.0**
   - Historical research dataset with shots/xG/events/lineups. Non-commercial restriction means no production/commercial or public raw-data distribution. Existing archive findings remain research-only.

6. **football-data.co.uk**
   - Provides extensive historical match results, statistics, odds and referee fields, and states data are free for private individual/personal betting or academic research only.
   - Its current fair-use policy explicitly excludes commercial and AI data-training products and limits automated downloads to light use (at most twice weekly). Do not use it as an automated AI training/production feed. Manual private historical research may be considered within its terms; no raw redistribution.

7. **Understat / FBref / FotMob / SofaScore / WhoScored / Transfermarkt scraping**
   - A free webpage or community scraper is not proof of an open data licence or model-training permission. No automated scraping or model import until written terms/licence authorize it.

8. **Soccer Data Free API / other proprietary free-tier APIs**
   - A free quota does not make a proprietary API an open dataset. Do not add to the open-source feed or publish raw responses. Existing collector remains isolated research code and is not part of this source plan.

9. **Odds**
   - No fully verified, timestamped, open-licence current odds feed covering all five leagues was identified. Historical football-data.co.uk prices are not an automated production feed under its published terms. Odds/EV remain UNKNOWN; no EV is calculated.

## V63 code changes on isolated branch
- Tightened prospective lock source freshness and snapshot-identity gates.
- Added strict team-history readiness: minimum 10 prior matches per team in the same league, maximum 14-day history age; strictly earlier match dates only.
- xG requires complete last-five windows for both teams; if absent, xG and Harman remain null while independently eligible Form may remain available.
- Added reconciliation and canonical workbook SHA-256 identifiers to the lock manifest.
- Added regression tests for freshness, minimum history, same-day/other-league exclusion and source snapshot mismatch.
- Added OpenFootball CC0 collector and included it in the branch's daily snapshot workflow and PR regression tests. It is independent evidence only and does not auto-promote any source.

## CI / test status
- Earlier CI initially failed because two test modules that existed only on a separate audit branch were mistakenly referenced. Those references were removed.
- The corrected PR workflow now includes `test_prospective_pipeline.py` and `test_openfootball_collector.py` alongside the existing regression suite.
- Await the latest run on PR #2 before marking the branch's regression suite PASS.
- Offline/synthetic tests do not count as real prospective match locks.

## Remaining blockers / next steps
1. Run OpenFootball collector in the PR branch CI and capture actual five-file snapshot hashes/row counts; then implement exact three-source reconciliation (OpenFootball, Open-Matchday, ESPN) using league/date/home/away and score for completed fixtures. Ambiguous names remain unresolved.
2. Obtain and inspect the private canonical workbook locally; do not upload its contents or licensed source data into the public repository. Reconcile current fixtures to the 529-row historical archive with exact team aliases.
3. Keep xG tracks separated. Use only exact-matched historical StatsBomb/XGMind/OpenPlay candidates after licence review; do not fill 2026/27 xG until a suitable current-season source is found.
4. Do not automate injury/lineup/referee/odds fields without an openly licensed timestamped source for each match.
5. Continue the 100+ genuine prospective locks only when the canonical workbook is installed in a private runner and source gates pass. Current real prospective lock count remains 0.
6. Production status remains HOLD.

## Source references
- Open-Matchday README and terms: https://github.com/oladeeayo/open-matchday
- OpenFootball JSON and CC0: https://github.com/openfootball/football.json
- StatsBomb Open Data: https://github.com/hudl/open-data
- Football-Data personal use/fair use: https://football-data.co.uk/data and https://football-data.co.uk/contact.php
- Existing V63 draft PR: https://github.com/ufukblt/Futbol/pull/2
