# V150 — PitchAPI lock pipeline repair and xG discrepancy triage
Audit date: 2026-12-14
Phase 1: ACTIVE / HOLD. No coefficients changed.

## 1. Pipeline failure diagnosed and corrected
Failed run 49337455249 had two separate defects:
- Fixture reconciliation summary code used sum(bool-expression-and-string), which attempted int + str and raised TypeError. The fixture fetch and reconcile commands had already succeeded (53/53 matched), but the summary step failed.
- Forecast lock generator was configured for 168 hours, while the private Supabase lock-ingest function explicitly rejects any lock more than 48 hours before kickoff. This caused HTTP 422 LOCK_VALIDATION_FAILED.

Corrections committed:
- .github/workflows/pitchapi-live-verification.yml: upcoming fixture count now uses sum(1 for ...); lock generation window reduced to 48 hours; HTTPError response body is printed on failure.
- create_pitchapi_prospective_locks.py: rejects max_hours_to_kickoff above the server's 48-hour limit.
- test_create_pitchapi_prospective_locks.py: regression test verifies 168-hour requests are rejected.

Verification:
- Regression test run 49339432871: SUCCESS.
- Full PitchAPI workflow run 49339432325: SUCCESS; all 19 pipeline steps completed.
- Reconciliation: 53 records, 53 matched, 0 unmatched, 53 upcoming matched.
- History merge: 394 historical rows + 19 current rows; 404 unique matches; 9 duplicate IDs collapsed; 5 IDs with changed shot payload hashes; 0 rejected rows.
- Feature build: FEATURES_READY; 102 team-venue feature rows; 0 unresolved team IDs; 0 fixture rejections; 0 feature rejections.
- Drafts: 53 fixtures; 47 READY; 53 with PitchAPI xG, Form and Harman50 tracks present.
- Lock creation: 4 eligible within 48 hours; 49 skipped because outside the window.
- Lock storage: 4 submitted, 4 duplicates, 0 newly created; endpoint returned APPEND_ONLY_LOCKS_STORED.
- Supabase still contains 9 unique immutable locks, all 9 pre-kickoff and SHA-256 hashed. No new locks were fabricated. The 4 submitted IDs were already stored.
- Post-match audit submitted 19 matches; 0 completed locks matched in that run.

Sanitized pipeline summary: https://github.com/ufukblt/Futbol/blob/main/reports/pitchapi_live_pipeline_summary.json
Successful workflow: https://github.com/ufukblt/Futbol/actions/runs/49339432325

## 2. Seven high xG-difference fixtures triaged
Using the exact league/date/home/away join between PitchAPI and XGMind, seven current-season fixtures have at least one side differing by more than 0.5 xG. The match scores agree; this is an xG model/definition difference, not a fixture result mismatch.

Penalty decomposition reveals a material definition effect:
- Osasuna vs Racing Santander (2026-10-18): PitchAPI home xG 4.20 = npxG 3.41 + penalty xG 0.79; XGMind home xG 3.42. The discrepancy is almost entirely explained by penalty inclusion/definition.
- Angers vs Marseille (2026-10-18): PitchAPI home 2.02 = npxG 1.23 + penalty 0.79; XGMind home 2.06. Away PitchAPI 3.30 = npxG 2.51 + penalty 0.79; XGMind away 2.77. Penalty treatment explains part, but not all, of the difference.
- Strasbourg vs PSG (2026-10-17): home PitchAPI 0.96 vs XGMind 1.55 with no penalty xG on home side; unresolved model difference. Away PitchAPI 2.61 vs XGMind 2.75.
- Hamburger SV vs Stuttgart (2026-10-17): away PitchAPI 2.30 vs XGMind 1.71; no penalty xG recorded.
- Leverkusen vs Stuttgart (2026-10-31): away PitchAPI 3.43 vs XGMind 2.88; no penalty xG recorded.
- Leipzig vs Augsburg (2026-11-07): home PitchAPI 2.22 vs XGMind 1.68; no penalty xG recorded.
- Frankfurt vs Koln (2026-10-16): home PitchAPI 1.32 vs XGMind 1.84; no penalty xG recorded.

Shot-level reconciliation was attempted using provider_match_id AND exact shot_payload_sha256. No exact matching shot snapshots were available for these seven fixtures in the currently ingested 64-match shot table. Therefore the remaining model differences cannot yet be explained at shot level.

Decision:
- Keep PitchAPI and XGMind xG separate.
- Keep npxG and penalty xG as separate fields; never compare total xG to npxG without adjustment.
- Quarantine these seven fixtures from any source promotion decision until same-hash shot payloads or provider definitions resolve the differences.
- Do not average sources and do not modify coefficients.

## 3. Next execution order
1. Expand exact-hash shot coverage for current-season PitchAPI matches, prioritizing the seven discrepancy fixtures if quota permits.
2. Add detailed payload-hash conflict IDs, old/new hashes, observation timestamps and selected latest source to the sanitized merge report; preserve both versions in the private audit trail.
3. Continue prospective locks only for genuine fixtures inside the 48-hour gate; current progress remains 9/100.
4. Re-run the source-level xG comparison after shot coverage expands.
5. Keep StrikerAPI and LeagueSpy unactivated until their authorized keys/live payloads are available; no secrets can be created or read through this audit.

Raw payloads remained runner-local and were removed after the successful workflow. Forecast values were not committed to the public repository. Phase 1 remains open.