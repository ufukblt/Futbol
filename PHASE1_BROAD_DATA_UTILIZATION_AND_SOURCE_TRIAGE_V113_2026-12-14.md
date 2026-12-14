# PHASE 1 — Broad data utilization and source triage V113
Date: 2026-12-14

## Instruction applied
Use every source that can materially improve match identity, fixtures, results, team strength, form, xG, shots, lineups, injuries, odds, referee/card/corner features, or auditability. Keep providers independent. A source is not promoted merely because it advertises coverage; every source needs schema, coverage, provenance, timestamp and rights checks.

## Newly discovered candidates

### Sports Data Vault
URL: https://www.sportsdatavault.com/en/data/
- Public description advertises match statistics for Livescore-listed competitions, shots, corners, possession, cards, crosses, throw-ins, xG, shot maps with xG per shot, player ratings and 42 team statistics per half.
- Claims all competition coverage complete from September 2026; Europe's top five complete from August 2025, with earlier seasons/other competitions potentially partial.
- Free sample covers the last 7 days (reported 9.7 MB). Full archive is advertised as a one-off US$99 purchase; monthly US$10 plan includes current-season daily rebuilds and raw daily snapshots.
- Candidate value: potentially closes recent five-league shots/xG/corners/cards/half-split statistics and provides a free sample to inspect before spending.
- Unknown: exact per-league counts, provider/source provenance, whether raw data is scraped/relicensed, commercial use, model training, retention and redistribution. Do not purchase or ingest production data until terms and sample schema are checked.
- Decision: PRIORITY sample validation; rights status UNVERIFIED.

### Sports Data Platform
URL: https://sportsdataplatform.me/
- Site advertises 2,293,620 matches, 33,030 teams, 1,659 competitions, 4,961,668 statistics rows and 10,576,375 odds rows; results since 2000 and tables since 1938/1946.
- Claims canonical IDs, UTC JSON REST, match stats including xG only where coverage is observed, and timestamped bookmaker/market/line/outcome odds snapshots.
- Candidate value: possible unified fixture/result/stat/odds crosswalk and timestamped odds history.
- Unknown: provider identity and upstream sources, exact five-league coverage by season, field completeness, licensing, commercial/model training, rate limits, archive revision semantics and whether timestamps are actual observed timestamps or reconstructed.
- Decision: DISCOVERY ONLY. Treat large counts as vendor claims until sample records, methodology, terms and historical timestamp evidence are independently verified.

### Soccer Data
URL: https://soccer-data.co/
- Site advertises 1,100 competitions, 10 years of history, fixtures/results, live scores, confirmed lineups, events, player/team stats, standings and odds.
- Candidate value: fixtures, confirmed lineups and event cross-check if it covers target league seasons.
- Unknown: xG availability, exact five-league season coverage, price/quotas, terms, upstream provenance, timestamp retention and model-training rights.
- Decision: DISCOVERY ONLY pending free sample and terms.

### 11.football source directory
URL: https://11.football/categories/data-apis
- Recently checked directory compares 29 football APIs/datasets, including free tiers, competition coverage, event/lineup/odds/xG fields and pricing.
- Use as a discovery index, not evidence of legal permission or data quality. Confirm every critical claim on provider's own documentation.
- Decision: use it as a recurring source-discovery index; do not ingest the directory itself.

## Other source candidates retained
| Source | Useful fields | Target role | Status |
|---|---|---|---|
| StrikerAPI | Events, shots, shot xG, xg_point_in_time | Historical shot data / chronological model benchmark | Priority API validation; xg_point_in_time is model-vintage-safe, not historical capture proof |
| OpenPlay | Events, every shot with xG, lineups, cards, team/player match stats | Historical event archive | Highest-priority archive retrieval; release/checksum still unresolved |
| Football Charts | Results, goal minutes, tables, team stats, xG, closing/opening odds on paid plans | Results/odds/xG cross-check | Validate five-league completeness and written training rights |
| World Football Database | Results and upstream source/license per row | Long-history result validation | Open archive candidate; checksum/schema audit required |
| Football Charts Zenodo | Results, half/full-time scores, goal times | Independent results validation | Open archive candidate; validate UTC and version |
| Wyscout public dataset | Match events | Event benchmark | 2017/18 sample only; verify exact terms |
| StatsBomb Open Data | Events, shots, xG labels | xG-model benchmark | Selected competitions; research terms only |
| Impect Open Data | Packing, packing-xG, possession value | Bundesliga feature benchmark | 2023/24 only; license check |
| ClubElo | Daily team Elo | Team-strength prior | Verify terms and crosswalk |
| Understat | Shot-level xG and coordinates | Independent xG comparison | Underlying data license unclear; no automated production use |
| XGMind | Match-level xG | Historical benchmark | Competition quarantine and provenance/rights review |
| 11footy | Events, shots, xG, lineups | Research comparison | CC BY-NC; exclude commercial model training |
| football-data.co.uk | Results, basic stats, odds | Personal/academic cross-check only | Explicitly excludes commercial/AI training |
| PitchAPI | Shot xG/xGOT, lineups, events | Technical schema reference | Explicitly not a licensed betting feed; do not use in betting integration |
| Sportmonks | Match/team/player xG and fixtures | Paid provider candidate | Pricing and rights require review; trial not proof of training rights |
| SoccerData / other APIs in directory | Fixtures, odds, lineups, stats | Additional provider candidates | Discover only until sample/rights pass |

## Source-use architecture
1. Results/fixtures/identity layer: OpenFootball (CC BY-SA), official league fixtures/tables, World Football Database, Football Charts, Sports Data Platform and Soccer Data only after their own validation. Maintain canonical IDs and provider-specific crosswalks.
2. Shot/xG layer: StrikerAPI, OpenPlay, StatsBomb, Understat and Sports Data Vault as separate provider namespaces. Never combine provider xG values into one field.
3. Odds layer: Football Charts and Sports Data Platform candidate timestamped historical odds; football-data.co.uk only where personal/academic fair-use conditions apply. Keep opening, closing and observed snapshots distinct.
4. Team-strength/form layer: ClubElo, official results, provider team stats and existing Form model as separate feature families.
5. Corners/cards/shots layer: Sports Data Vault, Football Charts, validated API providers, and official match reports. Store home/away, half splits, source and timestamp independently.
6. Lineups/injuries/referees: official club/league match sheets first; API predicted lineup separate from confirmed lineup; injury reports carry source and observed timestamp. Never infer missing injury data.
7. Tracking/physical layer: SkillCorner, Metrica, IDSSE and Impect samples only for methodology/feature experiments; not full five-league coverage.

## Mandatory validation matrix for every source
- Exact league and season coverage counts for all five leagues.
- Match-level key uniqueness and canonical ID reconciliation.
- Home/away field completeness, score and kickoff UTC validity.
- xG field null rates, shot count, xG sum vs team aggregate, penalty/npxG separation where available.
- Capture timestamp vs kickoff; model vintage vs observation vintage; no post-kickoff leakage.
- Historical revision/overwrite behavior and checksum availability.
- API quota, rate limits, paging, error behavior and daily cost.
- Upstream provenance and exact license version; commercial use, model training, derived products, retention and redistribution rights.
- Missing values remain MISSING/UNKNOWN/UNVERIFIED; no coercion to zero.

## Execution order
1. Inspect Sports Data Vault free 7-day sample: schema, five-league match coverage, xG/shot-map, corners/cards/half splits, duplicate keys, timestamps and provenance. No purchase before this audit.
2. Inspect Sports Data Platform and Soccer Data sample endpoints; verify provider identity, per-season coverage, exact odds observation timestamps and rights.
3. Retry OpenPlay downloader/checksum path and independently audit its 125 parquet assets and data_issues/known_gaps.
4. Use StrikerAPI free credits on one historical and one upcoming match per league; test `xg_point_in_time` and shot maps without treating them as historical pre-match captures.
5. Download and validate World Football Database and Football Charts Zenodo result archives; use only as independent result/identity cross-checks.
6. Build a provider registry with independent adapters and no provider blending; only then decide which source feeds which feature family.

## Gate
New sources are candidates, not certified inputs. Phase 1 remains HOLD. No model coefficients or existing 529-match workbook records are modified by this register. No paid subscription or purchase is authorized by this research note.