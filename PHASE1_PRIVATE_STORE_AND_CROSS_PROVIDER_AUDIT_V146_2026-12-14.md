# V146 — Private data store audit: PitchAPI, XGMind, predicted XIs and forecast locks
Audit date: 2026-12-14
Supabase project status: ACTIVE_HEALTHY
Phase 1: ACTIVE / HOLD.

## 1. Current-season PitchAPI xG — actual database verification
Private Supabase table public.pitchapi_match_xg:
- 394 matches, 2026-10-16 through 2026-12-13.
- All five target leagues: Bundesliga 70, La Liga 81, Ligue 1 70, Premier League 87, Serie A 86.
- xG complete: 394/394.
- npxG complete: 394/394.
- xGOT complete: 0/394 (not supplied in the stored match summary).
- All 394 match rows have shot-payload hashes.
- public.pitchapi_shot_xg_snapshots: 2,358 shot rows across 64 unique matches.
- public.pitchapi_team_venue_strength_ready: 192 rows, 96 teams, two venues per team, all five leagues; every row has xG/xGA and npxG/npxGA, with 3–5 matches per venue.
- Data is private in Supabase; raw provider payloads are not in the public GitHub repository.

Important timing: match xG and shot events are post-match. They can be used as historical inputs only after the match has completed and the source observation precedes the later target fixture cutoff. They cannot be used for the same match's pre-match prediction.

## 2. Direct current-season cross-provider xG comparison
Joined PitchAPI and XGMind by normalized league/date/home/away on 2026/27 matches:
- 151 exact fixture overlaps.
- Home xG correlation: 0.9821.
- Away xG correlation: 0.9864.
- Home MAE: 0.123 (from per-league aggregation); away MAE: 0.1102 (from direct aggregate SQL calculation).
- Home bias PitchAPI minus XGMind: -0.0506.
- Away bias: -0.0208.
- Home RMSE: 0.1799; away RMSE: 0.1592.
- 23/151 matches had both home and away xG within 0.05.
- 7/151 had at least one side differing by more than 0.5.

Per-league absolute differences:
| League | Matches | Home MAE | Away MAE | Both sides within 0.05 | Large difference >0.5 |
|---|---:|---:|---:|---:|---:|
| Bundesliga | 28 | 0.1429 | 0.1446 | 4 | 4 |
| La Liga | 27 | 0.1207 | 0.0833 | 4 | 1 |
| Ligue 1 | 28 | 0.1521 | 0.1357 | 2 | 2 |
| Premier League | 18 | 0.0867 | 0.0756 | 2 | 0 |
| Serie A | 50 | 0.1100 | 0.1036 | 11 | 0 |

This is a platform-level comparison, not proof of independent upstream xG models: XGMind's upstream provider is unnamed, and PitchAPI's upstream provenance is not fully established. The high correlation may reflect common upstream data/modeling. Do not declare either source ground truth or blend their xG.

## 3. PitchAPI predicted lineups — actual snapshot verification
Private Supabase table public.pitchapi_lineup_snapshots:
- 16 snapshot rows, but only 4 distinct fixtures: Premier League 1, La Liga 1, Serie A 2.
- Bundesliga: 0; Ligue 1: 0.
- Each fixture was polled 4 times within about 6 minutes; each has one distinct payload hash and one distinct home/away XI. Count 4 fixtures, not 16 independent lineup predictions.
- All 16 have lineup_status=PREDICTED_BOTH and home_lineup_type/away_lineup_type=predicted.
- All 16 are pre-kickoff snapshots.
- Each of the 16 has exactly 11 home starters and 11 away starters.
- Lead time: 603–759 minutes before kickoff (about 10.1–12.7 hours).
- These are predicted, not confirmed official lineups.
- Stored privately with payload hashes and provider fixture IDs.

This is genuine probable-XI data for three of five leagues, not a completed five-league lineup source. Keep separate from LeagueSpy; no model feature promotion pending rights and accuracy tests.

## 4. Prospective forecast lock progress
Private Supabase table public.football_forecast_locks:
- 9 immutable forecast locks.
- Premier League 2, La Liga 2, Bundesliga 1, Serie A 3, Ligue 1 1.
- All 9 have record SHA-256.
- All 9 were locked before kickoff and input_cutoff_utc is before kickoff.
- Invalid timing rows: 0.

Audit table:
- 5 distinct forecast audits.
- All 5 have audit SHA-256.
This is genuine progress but only 9/100 required prospective locks; Phase 1 closure criterion is not met.

## 5. Missing-source corrections
Supabase confirms:
- public.strikerapi_shot_xg: 0 rows. No StrikerAPI key/live ingest.
- public.openplay_historical_match_xg: 0 rows. OpenPlay release workflow's report says BLOCKED HTTP 404; no OpenPlay ingest.
- public.xgmind_public_archive_match_xg: 7,601 rows, 2023-01-18 to 2026-11-08; five leagues, every row has source snapshot hash. Rights/provenance remain unresolved and use remains restricted research only.

## 6. Decisions
1. PitchAPI is currently the most operationally mature private current-season source: 394 complete match xG rows and 192 team-venue xG/xGA inputs. Keep internal-only pending written betting integration clarification.
2. XGMind is the largest currently ingested independent platform comparison set (7,601 rows), but not an approved production source because upstream provenance/rights remain unresolved.
3. PitchAPI predicted XI is a real three-league backup; it does not cover Bundesliga/Ligue 1 in the current snapshot.
4. LeagueSpy remains primary candidate for five-league probable XI, but still has no API key/live ingestion.
5. StrikerAPI and OpenPlay must remain marked not ingested.
6. 9 valid prospective locks are not enough; continue accumulating real locks, no synthetic records.
7. No coefficients or model outputs were changed.

## 7. Next execution sequence
- Reconcile PitchAPI 394 current-season rows against the 529-match canonical workbook; preserve all provider values and report exact overlap/missing keys.
- Expand shot-level PitchAPI coverage from 64 matches to the rest of the 394 only if quota and source rights allow.
- Keep the 151-match PitchAPI/XGMind discrepancy audit as a separate source QA report; investigate the 7 large-difference matches.
- Fill missing Bundesliga and Ligue 1 predicted XI coverage using an authorized source; continue official-XI accuracy tracking for all providers.
- Keep 9/100 lock count visible and add only genuine pre-kickoff locks.
