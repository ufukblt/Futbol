# PHASE 1 — Results, xG and odds source expansion V112
Date: 2026-12-14

## New source: Football Charts
Official pages:
- About / provenance: https://www.football-charts.com/about
- Pricing / rights: https://www.football-charts.com/football-api-pricing
- xG coverage: https://www.football-charts.com/xg-data
- Open Zenodo dataset: DOI 10.5281/zenodo.22295583 (linked by provider site).

### What it supplies
- 98 leagues, 44 countries. Free API: current and previous season, 200 requests/day with free key (100 before email confirmation); no-key access 25 requests/day/IP.
- Paid Personal plan: €19/month or €190/year; historical results back to 2015 (2019/20 excluded), team match statistics, match xG and closing market-average odds; 5,000 requests/day.
- Commercial plan: €39/month, 25,000 requests/day for apps/sites/bots/channels.
- Provider reports 246,987 finished matches in 98 leagues; 145,347 with team match statistics; 52,291 with xG; 243,864 with closing odds (counted 29 Nov 2026).
- xG page counted 53,093 matches with both teams' xG across 75 leagues as of 13 Dec 2026. xG begins in 2022 and varies by league/season. No shot-by-shot xG, shot maps or player xG.
- For Premier League 2025/26, page reports 380/380 matches with xG and closing odds. This does not imply same coverage in the other four leagues; obtain the per-league coverage CSV before any purchase/use.

### Rights and caveats
- Free-key and Personal plans are personal/research use with attribution; raw redistribution prohibited.
- Commercial plan is explicitly intended for apps/sites/bots/channels. This page does not, by itself, establish permission to redistribute raw data or train models commercially; get written confirmation for model training, derived products, betting-related use and retention before relying on it.
- The provider says xG is sourced from third-party statistics providers; model methods may vary by league. Treat this as a provider-specific xG namespace and do not merge with other xG feeds.
- The public open Zenodo dataset is a separate result/goal-timing dataset with CC BY 4.0, not the paid match-xG feed. Do not assume the open dataset contains xG or odds.
- Decision: strong candidate for results/goal timing and a possible low-cost xG/closing-odds source, subject to five-league coverage matrix and written training rights. Free tier alone does not include xG or historical seasons.

## New open results archive: World Football Database
Zenodo DOI: https://doi.org/10.5281/zenodo.24420784
- 114,654 completed results across 57 competitions, 1888/89–2025/26.
- CC BY 4.0; only rows from CC0 upstream sources are included; each row records upstream source and license.
- Includes Premier League and selected European domestic leagues, but coverage is not guaranteed for all five target leagues/seasons.
- Results only, not xG, shots, lineups or odds.
- Decision: candidate for independent result cross-check and canonical match identity reconciliation, not a replacement for xG source.

## New open results archive: Football Charts Zenodo
Zenodo DOI: https://doi.org/10.5281/zenodo.23348754
- 76,991 completed matches from 92 leagues, February 2023–July 2026, with half-time/full-time scores and goal minutes.
- CC BY 4.0; UTC kickoff field was corrected in version 2026.10. Earlier versions had local-time/date issues, so pin the corrected version and validate timezone fields.
- No betting odds in this open result dataset; odds archive is separate.
- Decision: independent results and goal-time cross-check; not xG.

## Updated source role matrix
| Source | Primary role | Coverage / depth | xG | Rights / limits | Current decision |
|---|---|---|---|---|---|
| StrikerAPI | Historical shot events, shot xG, point-in-time-model xG | Five leagues; 2012/13+ with varying completeness | Shot xG + xg_point_in_time | Provider claims training and commercial derived outputs; no raw redistribution; no record revision history | Priority API validation; not proof of historical pre-kickoff capture |
| OpenPlay | Historical event and shot benchmark | Five leagues 2014/15–2025/26; per-league coverage ~99.7–99.98% in README | Shot-level | CC BY 4.0 claim; release asset currently unresolved and upstream rights need audit | Highest-value historical shot benchmark if download verified |
| Football Charts API | Results, goal minutes, team stats, xG and closing odds | 98 leagues; xG from 2022; per-league completeness varies | Team match xG only | Free tier no xG; Personal research-only; Commercial plan; model-training permission needs written confirmation | Candidate for low-cost results/xG/odds, not shot xG |
| World Football Database | Historical results cross-check | 57 competitions, 1888/89–2025/26 | No | CC BY 4.0 filtered CC0 upstream rows | Open result archive candidate |
| Football Charts Zenodo | Results and goal timing cross-check | 92 leagues, Feb 2023–Jul 2026 | No | CC BY 4.0 | Open result archive candidate |
| StatsBomb Open Data | Event/shot model benchmark | Selected competitions/seasons | Event-derived shot xG | Research/publication terms; selective coverage | Supplementary research only |
| XGMind | Historical match xG | Broad archive; known competition contamination | Match xG only | Upstream provenance unresolved | Quarantine |
| Understat | Historical shot xG | Top five from 2014/15 | Shot xG | No clear official reuse license | Do not automate pending permission |
| PitchAPI | Current shot xG | 77 competitions; free current+previous season | Shot xG and xGOT | Explicitly not licensed for betting integration | Exclude from betting product pipeline |
| 11footy | Historical event/shot data | Five leagues and more | Shot xG | CC BY-NC 4.0 | Exclude commercial training |

## Recommended execution order
1. Use free Football Charts coverage CSV and free API only for current/previous-season results/fixtures; do not expect xG on free plan.
2. Download the two CC BY 4.0 results archives and verify publisher checksums/manifest, duplicate keys, kickoff UTC and upstream provenance. Do not merge them into the canonical workbook until validated.
3. Obtain Football Charts per-league xG coverage CSV and determine whether all five leagues meet the required season thresholds. Do not purchase based on PL coverage alone.
4. Request written clarification from Football Charts for model training, commercial derived outputs and betting-related use; paid Commercial plan alone is not assumed to grant those rights.
5. Continue StrikerAPI five-league schema/field validation; separate model vintage from actual observation timestamp.
6. Continue OpenPlay download remediation and verify all 125 event parquet assets and checksum manifests.

## Remaining gates
- No new source has yet passed full five-league, multi-season, shot-level xG, legal training rights and point-in-time observation requirements together.
- Football Charts can potentially close result/goal-time/closing-odds gaps, but its free plan does not provide historical xG.
- Phase 1 remains HOLD; no Phase 2/3 transition.