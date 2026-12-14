# V154 — Independent xG source decision matrix
Date: 2026-12-14
Phase 1: ACTIVE / HOLD

## Decision summary
The source review now separates actual downloads, documentation-only candidates, blocked sources and paid options. No provider xG values are blended, and no source is promoted to the live prediction model solely because it advertises coverage.

| Source | Data value | Coverage / recency | Rights and access | Decision |
|---|---|---|---|---|
| 11footy | 552,827 tracked shots with provider xG verified across five downloaded league databases | Historical seasons from 2014/15; latest release built 2026-11-10; current season partial; one future-dated Ligue 1 fixture contains 27 shot/xG rows | CC BY-NC 4.0; ML/betting-model permission not explicit | Isolated historical non-commercial QA only; not ingested or activated |
| OpenPlay | Advertised 669,404 shot xG and 41.6m events | 2014/15–2025/26; no 2026/27 feed | CC BY 4.0 stated, but official release page/assets returned 404; upstream provenance unresolved | Blocked until official assets/checksums reachable |
| StatsBomb Open Data | Event-level shot xG, locations, lineups; useful independent benchmark | Selected male Big Five seasons only; no complete five-league season coverage | Public research/genuine interest; attribution and logo required; commercial/ML permission not explicit | Documentation coverage verified; selected-season research candidate only |
| Understat | Shot-level xG, location, player, situation; team match xG/xGA/npxG/npxGA described | Five leagues from 2014/15; current access inconsistent; no official API | No open licence or explicit automated scraping/model-training permission identified | Public reference only; no automated ingestion |
| xGTables Understat archive | Advertised 16,111 matches and 405,363 shots for 2017/18–2025/26 | 2026/27 tables use Sportmonks but are not downloadable | Third-party mirror; no sufficiently clear data reuse grant established | Research lead only; no ingestion |
| Football Charts | Match-level team xG and closing odds; coverage CSV | Free CSV verifies coverage only; xG starts 2022 and is paid; no shot-level data | Personal/research plans; commercial API requires separate plan; upstream xG model differs by league and is undisclosed | Coverage QA only on free tier; paid source not activated |
| StrikerAPI | Shot map, own xG and leakage-safe historical `xg_point_in_time`; five leagues claimed | Documentation from 2012/13, mostly complete from 2013/14; daily data updates | Provider terms explicitly allow own-model training and derived commercial/betting outputs while account remains open; raw redistribution prohibited | Best rights-transparent API candidate; no API key/live response yet |
| Footiqo free Big Five 2025/26 | Advertised results, xG, shots, corners, cards and team stats | Exact five leagues and one season | Free file not received; free-file ML permission and upstream rights not confirmed | Conditional acquisition candidate; do not train until written confirmation |
| XGMind | Historical/current-season match xG | Existing private archive and historical checks | Archive licence scope and upstream xG provenance unresolved | Restricted research/parity only |
| PitchAPI | Operational shot-level snapshots and pre-match lock pipeline | Current 2026/27 data; five payload revisions and hash joins audited | Betting integration/upstream rights still require clarification | Keep separate; current pipeline and immutable locks remain operational |

## Priority order
1. Keep PitchAPI operational and continue collecting genuine pre-kickoff locks; no synthetic locks.
2. Use 11footy only for isolated non-commercial historical QA after quarantining the PSG–Rennes future-dated fixture. Do not train or publish model outputs from it until rights are clarified.
3. Continue StrikerAPI activation only after an official API key is available through the user's own account; then run a five-league, low-credit smoke test and capture hashes/timestamps.
4. Seek Footiqo's written confirmation for the exact free 2025/26 file and its upstream rights before any model use.
5. Keep OpenPlay blocked until the publisher restores official release assets or supplies a verified alternate host.
6. Use StatsBomb only for the seasons actually present and only within its public research terms.
7. Keep Understat/xGTables as manual/reference research until access and reuse rights are explicit.
8. Do not change coefficients, blend providers, use same-match post-kickoff events in pre-match features, or move to Phase 2.

## Phase 1 closure impact
The historical xG source inventory has improved: 11footy is now downloaded and checksum-verified, StatsBomb coverage is confirmed from the official competition index, and Understat's field coverage is mapped. But the rights, freshness, row-level timing, five-league live coverage and prospective lock requirements are not all cleared. Phase 1 remains OPEN; Phase 2 remains CLOSED.
