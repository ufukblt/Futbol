# V71 — Free xG source reassessment and Phase 1 decision

**Verified:** 2026-12-13  
**Scope:** Five major leagues; Premier League, La Liga, Bundesliga, Serie A, Ligue 1.  
**Decision:** Use a free-first, provider-separated architecture. Do not wait for paid StrikerAPI or scrape sites whose terms do not authorize automated reuse.

## Executive decision

1. **Current-season internal xG collection: PitchAPI Free — technically live and verified.** GitHub Actions run [49132914167](https://github.com/ufukblt/Futbol/actions/runs/49132914167) completed successfully. The secured importer wrote 52 complete match-level xG rows into the private Supabase table: Bundesliga 8, La Liga 12, Ligue 1 10, Premier League 10, Serie A 12. All 52 have complete home/away xG; npxG is not yet populated. This is a one-week observed window, not proof of full-season coverage or a long-term SLA. The provider explicitly says the API is not a licensed feed for betting integration; therefore do not redistribute it, expose it as a betting feed, or represent it as licensed sportsbook integration. Keep it internal and subject to current provider terms.
2. **Open historical benchmark: XGMind public archive — best open-licensed five-league historical source presently verified.** The 2026-12-13 source snapshot is CC BY 4.0 and states a 30-day public-distribution lag. The CSV has 25,595 xG-complete matches across all competitions; the five target leagues account for 7,601 complete pairs:
   - Premier League 1,438 (2023-01-18 to 2026-11-08)
   - La Liga 1,469 (2023-01-20 to 2026-11-08)
   - Serie A 2,275 (2023-01-21 to 2026-11-08)
   - Bundesliga 1,221 (2023-01-20 to 2026-11-08)
   - Ligue 1 1,198 (2023-01-27 to 2026-11-08)
   Current CSV Git blob SHA: `446d7b528979ed62e242e3930063b75e4ff23b89`. Existing Supabase table contains 7,601 big-five rows. The 30-day lag makes this historical/research data, not a current live pre-match source.
3. **Independent historical shot-model experiment: Wyscout open events (2017/18) — research only.** Its derived model experiment passed, but it is one season and must not replace provider xG or be promoted into production without further independent validation.
4. **StrikerAPI — optional, not required.** Free quota is too small for a five-league full shot-map pipeline; do not make Phase 1 depend on a paid upgrade or a key.
5. **Do not ingest OpenPlay until upstream is restored.** Multiple current GitHub endpoints/release paths returned 404; repeated failed workflow attempts are not useful. The import workflow is manual-only and its table remains empty.
6. **Reject 11footy for commercial use.** Its CC BY-NC 4.0 licence expressly restricts commercial use. It may be retained only as an isolated non-commercial research candidate after scope/attribution review.
7. **Do not scrape Understat or xGstats.** Understat has no verified reuse licence/official API. xGstats terms prohibit copying, scraping and republishing; its own site says figures are not intended as a basis for betting decisions.
8. **StatsBomb Open Data is a research challenger only.** It supplies shot events and StatsBomb xG for selected competitions/seasons, not a complete current five-league feed. Attribution and logo conditions apply to published analysis.
9. **Open-Matchday is useful for free fixtures/results/basic match stats, not xG.** Its own README says it has no xG, lineups, injuries or odds, and its compilation is non-commercial with upstream provider restrictions. Keep it for fixture reconciliation only.

## Verified current database counts

- `xgmind_public_archive_match_xg`: 7,601
- `pitchapi_match_xg`: 52 (current observed window; all complete xG pairs)
- `openplay_historical_match_xg`: 0
- `strikerapi_shot_xg`: 0

PitchAPI row window: match dates 2026-12-06 through 2026-12-13; ingestion run 3; observed-at timestamp 2026-12-13 UTC. The data is provider match-level output derived by summing shot-level xG, with response hashes retained. npxG/xGOT are null and must remain missing.

## Source separation rules

- Never pool XGMind xG, PitchAPI xG, Wyscout-derived shot estimates, or any future provider values into one series.
- Keep each provider's model/source key and snapshot hashes.
- Never backfill a historical pre-kickoff feature from a post-match observation.
- Missing npxG, penalty xG, lineups, injuries, odds and referee data remain null/unknown, never zero.
- Keep Form, provider-xG, and Harman model tracks independent until walk-forward tests demonstrate incremental value.
- Do not commit raw provider payloads, private workbooks or API keys to this public repository.

## Phase 1 exit status — still HOLD

The xG source-discovery and first live ingestion blockers have materially advanced, but Phase 1 is not complete:

1. **Live coverage/freshness:** obtain several consecutive scheduled successful snapshots and measure coverage by league, match and field; current 52-row window is a first verified run only.
2. **Feature completeness:** npxG/penalty xG and other fields are not populated; keep them optional and null unless a source provides them.
3. **Private canonical workbook access:** the canonical 529-match workbook is not in the public repository's `data/` folder, so the daily workflow cannot create prospective locks from it. Keep the workbook private; connect it through private storage or a secure offline ingestion path.
4. **Prospective locks:** verified immutable pre-kickoff locks remain 0/100. Need at least 100 eligible locks, 20 per league, over three untouched chronological windows.
5. **Model validation:** the previous 385-match retrospective three-window audit has an under-covered first window; xG has not established statistically reliable superiority over Form, and exact-score/top-3 prospective performance is not yet demonstrated.
6. **Operations:** complete private backup/restore verification, data freshness alerts, and quiet retry policy.

## Next implementation order

A. Keep PitchAPI Free as the internal current-season shot-xG collector; monitor daily and report five-league coverage and freshness.  
B. Keep XGMind as the CC BY 4.0 historical benchmark and ensure the daily import is synced to the latest 30-day-lag snapshot.  
C. Keep OpenPlay and StrikerAPI disabled as mandatory dependencies; no repeated retry loops.  
D. Connect the private canonical workbook to the prospective lock workflow without exposing it in GitHub.  
E. Accumulate 100 immutable pre-kickoff locks and run the three-window scoreline audit before any Phase 1 sign-off.

## Evidence links

- PitchAPI successful live ingestion: https://github.com/ufukblt/Futbol/actions/runs/49132914167
- XGMind open dataset: https://github.com/ddzyx/xgmind-football-xg-dataset
- OpenPlay release (currently inaccessible from importer): https://github.com/nlbair/openplay
- StatsBomb Open Data: https://github.com/hudl/open-data
- 11footy licence/data: https://github.com/fm-devlab/11footy-dataset
- xGstats reuse terms: https://xgstats.com/terms
- Open-Matchday: https://github.com/oladeeayo/open-matchday
- PitchAPI terms: https://pitchapi.dev/terms
