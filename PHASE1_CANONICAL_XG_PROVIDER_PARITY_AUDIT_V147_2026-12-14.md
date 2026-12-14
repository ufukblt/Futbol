# V147 — Canonical xG provider parity: XGTables vs PitchAPI vs XGMind
Audit date: 2026-12-14
Phase 1: ACTIVE / HOLD. No source promoted and no coefficients changed.

## 1. Canonical workbook xG source confirmed
The Library workbook's Mac_Duzeyi sheet has 529 rows. Its separate xG_Kaynak_Kapsam sheet explicitly records xGTables v1 CSV / Sportmonks as the xG provider for every target league:
- Premier League 107/107 paired xG
- La Liga 124/124
- Serie A 114/114
- Bundesliga 88/88
- Ligue 1 96/96
Total 529/529 paired xG.
The Mac_Duzeyi "Kaynak" field records the primary match/results source (Open-Matchday for 503 rows, xGTables/Sportmonks for 26 supplemental matches); it is not the xG provider field. This distinction is now explicit in the audit.
The xG source coverage is in workbook sheet xG_Kaynak_Kapsam; 26 supplemental match rows are listed in xG_Tamamlayici_Maclar.

## 2. PitchAPI vs canonical workbook — direct current-season comparison
Private Supabase PitchAPI data between 2026-08-15 and 2026-11-21: 232 match rows. Using a controlled team-alias crosswalk and exact league/date/home/away matching, then validating final scores:
- 197 matched fixtures.
- 197/197 final scores agree.
- 35 PitchAPI rows remain unmatched to the canonical workbook; do not merge these.
- 197 matches: home xG MAE 0.2844; away xG MAE 0.2250.
- Home bias (PitchAPI minus canonical) -0.0449; away bias +0.0222.
- Home RMSE 0.3688; away RMSE 0.3153.
- Home correlation 0.9140; away correlation 0.9363.
- 58/197 matches have at least one side differing by more than 0.5 xG.
- Only 6/197 have both sides within 0.05 xG.

Per league:
| League | Matched | Home MAE | Away MAE | At least one side >0.5 |
|---|---:|---:|---:|---:|
| Premier League | 39 | 0.2832 | 0.1702 | 13 |
| La Liga | 36 | 0.2945 | 0.2400 | 10 |
| Bundesliga | 42 | 0.3107 | 0.2869 | 16 |
| Serie A | 54 | 0.2749 | 0.2276 | 15 |
| Ligue 1 | 26 | 0.2495 | 0.1812 | 4 |

## 3. XGMind vs canonical workbook
XGMind 2026/27 rows in the canonical workbook date window: 674.
- 382 matched fixtures after controlled alias crosswalk.
- 382/382 final scores agree.
- 292 XGMind rows remain unmatched; do not force joins.
- Home xG MAE 0.2697; away xG MAE 0.2330.
- Home bias +0.0088; away bias +0.0417.
- Home RMSE 0.3516; away RMSE 0.3222.
- 98/382 matches have at least one side differing by more than 0.5 xG.

Per league:
| League | Matched | Home MAE | Away MAE | At least one side >0.5 |
|---|---:|---:|---:|---:|
| Premier League | 90 | 0.2480 | 0.2465 | 22 |
| La Liga | 74 | 0.2683 | 0.2755 | 22 |
| Bundesliga | 55 | 0.3118 | 0.2202 | 16 |
| Serie A | 110 | 0.2708 | 0.2184 | 30 |
| Ligue 1 | 53 | 0.2627 | 0.1945 | 8 |

## 4. PitchAPI vs XGMind
151 current-season fixtures overlap between PitchAPI and XGMind:
- Home MAE 0.1230; away MAE 0.1102.
- Home/away correlation 0.9821 / 0.9864.
- Home/away bias -0.0506 / -0.0208.
- Home/away RMSE 0.1799 / 0.1592.
- 7/151 have at least one side differing by more than 0.5 xG.

The two platform datasets are much closer to each other than either is to canonical xGTables/Sportmonks. This may indicate common upstream data or similar model methodology, but it does not prove common provenance. XGMind does not name its upstream xG provider; PitchAPI's upstream source chain is also not fully established.

## 5. Decision
- Keep canonical xGTables/Sportmonks values unchanged in the workbook; rights remain blocked for new ingestion/production.
- Keep PitchAPI separate and internal-only pending written betting-integration clarification.
- Keep XGMind separate and restricted research-only pending full licence/upstream provenance confirmation.
- Do not average or blend these sources. A 0.25–0.30 xG MAE is material for exact-score models.
- Investigate the 58 and 98 high-difference fixture sets before any feature promotion.
- The 35 unmatched PitchAPI rows and 292 unmatched XGMind rows must remain unmatched until the alias crosswalk and fixture scope are verified. Do not force joins.

## 6. Other private store findings carried forward
- PitchAPI: 394/394 match xG and npxG complete; 0/394 xGOT; 2,358 shot rows across 64 matches; 192 team-venue strength rows for 96 teams, 3–5 matches per venue.
- PitchAPI probable XI: 16 pre-kickoff predicted-both snapshots, 11 starters per side, only PL/La Liga/Serie A.
- Forecast locks: 9/100, all pre-kickoff and SHA-256 hashed; 5 audits hashed.
- StrikerAPI shot table: 0 rows.
- OpenPlay historical table: 0 rows; official release fetch still HTTP 404.

## 7. Next work
1. Review the high-difference match sets by league, provider, and xG distribution; isolate penalties, own goals, extra time, or provider model scale.
2. Finish exact crosswalk for unmatched rows; no forced matching.
3. Keep team strength features source-specific and time-cutoff aware.
4. Continue genuine forecast locks toward 100; no synthetic records.
5. Keep all rights and provenance blockers visible. Phase 1 remains open.
