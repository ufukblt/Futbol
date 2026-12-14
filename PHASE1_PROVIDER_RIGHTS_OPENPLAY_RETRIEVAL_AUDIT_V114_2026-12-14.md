# PHASE 1 — Provider rights, OpenPlay retrieval blocker and run audit V114
Date: 2026-12-14

## 1. Sports Data Vault: verified scope and rights decision
Official dataset page: https://sportsdatavault.com/en/data/
Terms: https://www.sportsdatavault.com/en/terms
- 2025/26 archive: 6,463 xG games, 142,597 shot rows, 1,617,206 xG team-stat rows, 4,433,203 xG player-stat rows; 33,839 match rows and 18,782 match_stats rows.
- 2026/27 archive: 24,289 xG games, 114,318 shot rows, 2,284,684 xG team-stat rows, 6,469,073 xG player-stat rows; 45,516 match rows and 30,604 match_stats rows.
- Advertises shot-level xG/xGOT, shot coordinates, player stats, 42 team statistics per match/half, shots, corners, cards, fouls, offsides, crosses, throw-ins, possession and weather.
- Raw daily snapshots begin 2026-09-03. Provider says five major leagues complete back to August 2025; other competitions may be partial.
- Free sample: last 7 days. Full archive US$99 one-off; monthly US$10; single season US$19.
- Terms restrict files to single-user research/internal analysis; no redistribution, resale, sublicensing, publication or public re-hosting. Derived works not reproducing substantial data are permitted.
- Provider says automated collection from public pages and public market APIs, not affiliated with Livescore, HKJC or Polymarket, and data supplied as-is without warranty.
Decision: research/backtest and QA candidate only. Not approved for public/commercial betting product or raw-data redistribution. Inspect free sample and seek written clarification on model training/derived prediction products before paying.

## 2. Football Charts: xG/odds facts
Official page: https://www.football-charts.com/xg-data
- Counted 53,093 matches with both teams' xG across 75 leagues on 2026-12-13; 53,008 also have full-time 1X2 market-average closing prices.
- Free coverage CSV: 949 league-season rows across 98 leagues, no key required.
- xG starts in 2022; results go back to 2015. No shot-by-shot xG, shot maps or player xG.
- Coverage varies by league and season; page confirms Premier League 2025/26 xG for 380/380. Do not extrapolate to other four leagues.
- Free API: 200 requests/day, current and previous season. All-seasons paid pass €49 one-off or €19/month, personal/academic/modelling use; 5,000 requests/day. Commercial API advertised at €39/month.
- Historical odds archive separately priced; advertised 2020/21–2025/26 opening/closing odds with multiple markets.
Decision: free coverage CSV is high-priority no-key audit input. Download and extract all five leagues by season before considering paid match-level xG/odds. Do not assume commercial API plan grants model-training or raw redistribution rights; obtain written confirmation.

## 3. StrikerAPI timing semantics clarified
Official page: https://strikerapi.com/docs/timing-and-rights
- Odds archive may include 14–22 snapshots per top-league match, from one/two weeks before kickoff to around 10 minutes before.
- Historical imports or later-refreshed final lines may have captured_at null; these cannot be treated as genuine point-in-time captures.
- xg is revalued by a model fitted using that season and adjacent seasons; xg_point_in_time uses earlier league seasons only. Model-vintage-safe does not prove events were observed before kickoff.
- Events/box scores update daily and are overwritten; no per-record revision history or revision ID.
- Terms allow storage, research, backtesting, own-model training and derived commercial products while account remains open. Raw feed/dataset/API redistribution is prohibited. League rights are not granted.
- No per-dataset upstream source list is published.
Decision: use xg_point_in_time for historical model-vintage comparisons only; keep observation timestamp separate. For pre-match features require actual captured_at_utc before kickoff. Null capture times are NOT PIT eligible. Preserve our own immutable raw response hash and timestamp for prospective collection.

## 4. OpenPlay retrieval blocker and current workflow status
Public release page: https://github.com/nlbair/openplay/releases
- Release listing describes data-v0.1.0 preview with 26,547 matches (26,536 in v1 scope), 41.6m events and 669,404 shots with xG; CC BY 4.0 attribution: openplay (Noah Bair).
- Existing workflow .github/workflows/openplay-historical-collect.yml resolves release assets through https://api.github.com/repos/nlbair/openplay/releases/tags/data-v0.1.0.
- That API URL previously returned HTTP 404 in a workflow attempt and the documented direct asset URL also returned 404. GitHub connector fetch attempts for public OpenPlay repo endpoints also returned 404 in this session.
- No archive was downloaded, no published checksum verified, and no OpenPlay rows ingested. Supabase table remains at zero rows per latest project audit.
Decision: do not rerun same failing URL blindly. Verify exact release tag/asset URLs from current release page, inspect asset links, or request corrected URLs from maintainer. If API endpoint remains 404, treat it as release discovery/access blocker, not ingestion-code bug. Preserve CC BY attribution in eventual manifest.

## 5. GitHub run audit
Latest commit V113: 2e998492144998c90610a5bcc07cd8ad16146591.
- Python regression test run 49283056037 completed SUCCESS.
- Daily five-league workflow run 49283053118 is marked FAILURE but jobs endpoint returned total_count: 0.
- With zero jobs, this is consistent with workflow/path-filter skip represented as failure in run listing; it is not evidence of a collector job failure. No job logs were available.
- Daily workflow path filters list specific collector and workflow files; a source-register-only markdown change should not need to run the data pipeline.
- No secrets, credentials or raw provider payloads were added.

## 6. Phase 1 impact
- New valuable fields: xGOT, xA, xG conceded, big chances, shot coordinates, player xG/xA, team stats by half, weather, referee, corners/cards/fouls/offsides, minute-by-minute in-play ticks.
- Sports Data Vault is research/internal-only under its terms; not a universal production solution.
- Football Charts is promising for match xG and odds but match-level xG and paid access; five-league season coverage requires free CSV audit.
- StrikerAPI has useful own-model training rights but historical observation-time and record-overwrite constraints must be respected.
- OpenPlay remains un-ingested because release retrieval is unresolved.
- Phase 1 remains HOLD: 100 genuine prospective immutable locks and three walk-forward windows per league are still unmet. No source is promoted to PIT-ready without timestamp evidence.