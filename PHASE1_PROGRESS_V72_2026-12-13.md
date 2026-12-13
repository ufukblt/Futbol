# PHASE 1 — V72 Progress Report
**Verified:** 2026-12-13 17:38 UTC  
**Status:** IN PROGRESS — NOT SIGNED OFF

## 1. Current verified progress

### PitchAPI live five-league source
Latest successful live workflow: [run 49141088347](https://github.com/ufukblt/Futbol/actions/runs/49141088347).

Supabase ingestion run 10 completed successfully:
- 394 unique completed matches across all five target leagues.
- 394/394 complete home/away xG pairs.
- 394/394 complete npxG pairs.
- 394/394 complete penalty-xG pairs.
- 394/394 have valid shot-payload and match-payload SHA-256 hashes.
- Maximum absolute difference in xG decomposition (xG − npxG − penalty xG): 0.000000 for both sides.
- Match-date coverage: 2026-10-16 through 2026-12-13.
- Ten rejected matches are explicitly marked `SHOT_SCHEMA_UNAVAILABLE`; they are excluded and never imputed.
- Current venue-feature table: 194 rows, 194/194 with npxG values and at least 3 games (3–5); source timestamps and match IDs retained.

League coverage:
| League | Matches | Complete npxG |
|---|---:|---:|
| Premier League | 87 | 87 |
| La Liga | 81 | 81 |
| Serie A | 86 | 86 |
| Bundesliga | 70 | 70 |
| Ligue 1 | 70 | 70 |
| **Total** | **394** | **394** |

Source registry `pitchapi_shot_xg` updated to ingestion run 10 and successful workflow run 49141088347.

### Isolated model-draft integration
- The offline model engine now accepts PitchAPI-only match history separately from workbook history.
- Each fixture's provider history is filtered by actual observation timestamp: observations after the input cutoff and same-day matches are excluded.
- Each draft records the normalized history file hash, league-history hash manifest, provider match IDs, feature hashes, cutoff and kickoff timestamps.
- Retrospective backtesting is explicitly disabled for this live snapshot because it does not provide historical point-in-time captures for past target fixtures. No hindsight-based score is counted as a pre-match test.
- Latest run generated 57 drafts: 44 passed the full READY gate; 57 had Form, PitchAPI xG and Harman50 objects. Drafts remain private and were not published.

### Prospective immutable locks
The private lock ingestion path is now live:
- Workflow: [49141088347](https://github.com/ufukblt/Futbol/actions/runs/49141088347)
- Lock payload status: `APPEND_ONLY_LOCKS_STORED`
- Latest run submitted 9 eligible lock payloads: 1 newly inserted and 8 correctly recognized as duplicates.
- Total unique private locks currently stored: **9/100**.
- League distribution: Premier League 2, La Liga 2, Serie A 3, Bundesliga 1, Ligue 1 1.
- All 9/9 independently checked for cutoff < creation ≤ lock < kickoff, all three model tracks, source hashes, record hash, source separation, as-of filtering, freshness and the 48-hour / 12-hour time gates.
- Post-match audit endpoint returned `AUDIT_COMPLETED`, with 0 completed-lock matches so far. This is expected: the 9 locked fixtures were still upcoming at audit time. Results are recorded separately after full time.

### Reliability and automated tests
- Python regression tests: [run 49141496750](https://github.com/ufukblt/Futbol/actions/runs/49141496750) — success.
- Source collector tests: [run 49141308242](https://github.com/ufukblt/Futbol/actions/runs/49141308242) — success.
- Offline model QA and lock-builder tests passed in the latest regression runs.
- Daily snapshot commit race was fixed by rebuilding the generated-data commit on top of the latest main branch; the retry-safe daily snapshot workflow completed successfully in [run 49139412357](https://github.com/ufukblt/Futbol/actions/runs/49139412357).
- Full 60-day PitchAPI pulls are now schedule/manual only; ordinary code pushes run tests but do not trigger another full provider quota pull.

## 2. Source separation and licensing decisions

- PitchAPI: active current-season internal source; provider xG and npxG remain in isolated tables/features. Provider terms do not grant a licensed betting-feed integration. Keep forecasts private, do not redistribute raw data, and do not claim sportsbook/feed licensing.
- XGMind: 7,601 historical big-five match rows in the existing archive; CC BY 4.0 with a publication lag. Historical benchmark only, not a live feed.
- OpenPlay: upstream download endpoints currently return 404; 0 rows imported. Kept out of automatic retry loops.
- StrikerAPI: optional; no key/data imported. Not a Phase 1 dependency.
- 11footy: CC BY-NC 4.0; not eligible for commercial use without separate permission.
- Understat: no verified commercial reuse/API permission; no scraping/ingestion.
- Wyscout-derived shot model: isolated 2017/18 experiment only; not promoted to production.

No provider xG series are blended. Form, PitchAPI xG and Harman50 remain separate tracks.

## 3. Phase 1 exit gates — still HOLD

1. **Prospective lock sample:** 9/100 unique locks so far. Required minimum remains 100, at least 20 per league, over three untouched chronological windows. Current counts are far below the per-league threshold.
2. **Post-match audit:** 0 audited locks so far because none of the locked fixtures had completed at audit time. The next scheduled runs must match completed results into the separate append-only audit table.
3. **Model validation:** the earlier 385-match retrospective report still has an under-covered first window. xG superiority over Form has not been established statistically. Exact-score, top-3/top-5, within-one-goal, scoreline NLL and calibration must be evaluated on prospective locks after results accrue.
4. **Historical PIT limitation:** current PitchAPI snapshots cannot be used to claim retrospective point-in-time backtest performance. This is deliberately reported as not evaluated, not fabricated.
5. **Canonical workbook:** the 529-match workbook structural audit remains valid, but the private Library workbook is not copied into the public repository or the daily runner. The new PitchAPI-only lock pipeline does not depend on that workbook.
6. **Security hardening:** `public.pitchapi_match_xg_quarantine` contains 26 rows and currently has RLS disabled. Direct table privileges for anon/authenticated were checked and are false, so this is not a confirmed public exposure, but it remains a configuration hardening item. Proposed SQL (not applied):
   ```sql
   ALTER TABLE public.pitchapi_match_xg_quarantine ENABLE ROW LEVEL SECURITY;
   ```
   Validate the service-side ingestion path after enabling RLS; do not add client policies for this quarantine table.

## 4. Sign-off decision

**Phase 1 is not complete. Do not advance to Phase 3.** Continue accumulating valid prospective locks and post-match audits, then run the three-window walk-forward scoreline evaluation. Keep missing/unverified data explicitly missing and preserve all source boundaries.

## Evidence
- PitchAPI successful workflow: https://github.com/ufukblt/Futbol/actions/runs/49141088347
- Python regression tests: https://github.com/ufukblt/Futbol/actions/runs/49141496750
- Source collector tests: https://github.com/ufukblt/Futbol/actions/runs/49141308242
- XGMind archive: https://github.com/ddzyx/xgmind-football-xg-dataset
- OpenPlay: https://github.com/nlbair/openplay
- 11footy: https://github.com/fm-devlab/11footy-dataset
- PitchAPI terms: https://pitchapi.dev/terms
