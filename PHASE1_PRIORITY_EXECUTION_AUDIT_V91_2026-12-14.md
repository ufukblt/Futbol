# Phase 1 priority execution audit — V91
Date: 2026-12-14
Status: ACTIVE / HOLD — not closed.

## A. Canonical 529-match workbook — locally verified
File: 2026_27_Futbol_Model_Merkezi_v11_ZAMAN_DUYARLI_TAKIM_GUCU.xlsx
Library file id: libfile_f784a6172bac81919a73b198adef0ad7
Bytes: 827,342
SHA-256: 20d12d701f64a0117461baedb4227410a090c152de518a07169cceed56e936d2
Local file path: /mnt/data/files/2026_27_Futbol_Model_Merkezi_v11_ZAMAN_DUYARLI_TAKIM_GUCU.xlsx
Python/openpyxl inspection:
- Mac_Duzeyi: exactly 529 match rows.
- Premier League 107; La Liga 124; Serie A 114; Bundesliga 88; Ligue 1 96.
- Date range 2026-08-15 to 2026-11-21.
- Home/away xG pairs: 529/529 complete.
- Home/away scores: 529/529 complete.
- Duplicate canonical keys (league,date,home,away): 0.
- Match result source field: 503 Open-Matchday rows and 26 xGTables/Sportmonks supplemental rows.
- xG_Kaynak_Kapsam sheet identifies xGTables v1 CSV / Sportmonks as the xG source for all five leagues and 529 matches, with 100% paired xG.
Rights status remains unverified for the exported xGTables/Sportmonks file. Preserve as private legacy research only; do not redistribute or merge into a newly cleared production source.
Additional stats are incomplete and must remain null where missing: the workbook's Veri_Doluluk sheet reports shots/on-target/fouls/cards/corners coverage below 100% in each league (approximately 92.05–96.77%).

## B. Private Supabase vault — still blocked
Read-only storage.objects query for bucket private-model-vault returned zero objects.
The local workbook hash matches the previously recorded expected hash, but no private bucket upload/fetch verification has occurred. Do not claim the GitHub runner can access this workbook until it is uploaded and fetched through private-model-fetch.

## C. XGMind archive — live database verified
Table public.xgmind_public_archive_match_xg: 7,601 rows; all 7,601 have paired home/away xG and 64-character source/match hash fields.
Coverage:
- Bundesliga 1,221; 2023-01-20 to 2026-11-08.
- La Liga 1,469; 2023-01-20 to 2026-11-08.
- Ligue 1 1,198; 2023-01-27 to 2026-11-08.
- Premier League 1,438; 2023-01-18 to 2026-11-08.
- Serie A 2,275; 2023-01-21 to 2026-11-08.
Latest source update: 2026-12-13 UTC. This is match-level xG, not shot-level xG; the archive does not prove historical pre-kickoff captures.

## D. PitchAPI archive — live database verified
- pitchapi_match_xg_snapshots: 874 rows, 404 distinct provider matches.
- 874/874 have complete xG and npxG.
- xGOT complete: 0.
- pitchapi_shot_xg_snapshots: 2,358 rows.
- observed_at_utc < kickoff_utc: 0 in match snapshot rows.
All current match xG rows are retrospective post-kickoff observations; exclude from pre-match historical features.

## E. Independent provider comparison — exact-key overlap only
Joined PitchAPI to XGMind on exact league + match date + normalized home team + normalized away team. Exact normalized punctuation-insensitive match count: 121 across the five leagues.
Per-league counts and MAE:
- Bundesliga: 13 matches; home xG MAE 0.144; away 0.144; total 0.262.
- La Liga: 27; home 0.121; away 0.083; total 0.170.
- Ligue 1: 28; home 0.139; away 0.137; total 0.224.
- Premier League: 16; home 0.088; away 0.077; total 0.141.
- Serie A: 40; home 0.116; away 0.105; total 0.184.
Overall: home MAE 0.121; away MAE 0.107; total xG MAE 0.192.
This is not a provider accuracy ranking: exact overlap is only 121 of 404 PitchAPI matches and remaining team-name mappings are unresolved. No fuzzy matching was used.

## F. OpenPlay — blocked by verified asset retrieval failure
Public search-indexed README/release metadata advertises 26,536 in-scope matches, 41.6m events and 669,404 shots with xG; five-league historical coverage 2014/15–2025/26 and declared CC-BY-4.0.
Actual GitHub Actions verification:
- Run 49243876009: release metadata API endpoint returned HTTP 404.
- Run 49243957430: direct documented checksums.json release asset URL also returned HTTP 404.
- No release assets downloaded; no checksum pass; no rows imported.
- Supabase table public.openplay_historical_match_xg exists but contains 0 rows.
- Source registry set to BLOCKED_UPSTREAM_ASSET_404; automatic import trigger paused. Manual workflow retained for future verified mirror.
Do not treat cached search snippets as downloaded data or as proof of rights. WhoScored upstream provenance and commercial/model-training permissions remain unresolved.

## G. Prospective forecast locks — 9/100
Current football_forecast_locks: 9 rows total. All 9 pass the current timestamp ordering (input cutoff and locked_at before kickoff), 64-char record hash format, and nonempty source snapshot reference checks.
League counts: Premier League 2, La Liga 2, Bundesliga 1, Serie A 3, Ligue 1 1. Target remains at least 20 genuine prospective locks per league (100 total).
Passing timestamp/hash-format checks is not a full external trusted timestamp or independent immutability audit. No locks were backdated or created during this audit.

## H. Actions completed in this checkpoint
- Rechecked canonical workbook from Library and verified exact local SHA-256.
- Queried Supabase private storage; confirmed bucket empty.
- Audited 7,601 XGMind rows by league, dates, paired xG and hash formats.
- Audited PitchAPI match/shot snapshot counts, xG/npxG completeness, xGOT availability and time leakage.
- Ran exact-key PitchAPI vs XGMind xG comparison and recorded per-league MAE.
- Ran two controlled OpenPlay retrieval attempts; both failed 404. Paused automatic retry to prevent repeated noisy failures.
- Updated provider registry provenance/status for OpenPlay, PitchAPI and XGMind.
- Preserved all forecast locks and model coefficients.

## I. Remaining hard blockers before Phase 1 closure
1. Upload canonical workbook to private-model-vault and verify runner-side size/hash fetch. This requires a supported upload path; current connected Supabase tools expose database/function operations but no Storage object upload action. The user may upload the file through Supabase Dashboard, or a storage upload connector must be enabled.
2. Obtain an accessible OpenPlay asset mirror or maintainer-provided release assets; otherwise keep OpenPlay blocked and continue without it.
3. Build explicit source-specific team alias crosswalks to expand PitchAPI/XGMind exact match overlap; no fuzzy auto-matching.
4. Verify 529 workbook's legacy xGTables/Sportmonks export rights before any new production use.
5. Build a true point-in-time pre-match feature archive; current 874 PitchAPI match snapshots are post-kickoff only.
6. Accumulate 100 genuine prospective locks (minimum 20 per league), then run at least three chronological validation windows and publish all required score/calibration metrics.
7. Diagnose the daily-free-snapshot workflow's repeated zero-job failures separately; do not assume source-data success from the Python regression workflow.

Phase 2/3 remain blocked. No production readiness claim.