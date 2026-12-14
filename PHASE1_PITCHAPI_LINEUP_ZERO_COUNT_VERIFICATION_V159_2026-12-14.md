# V159 — PitchAPI lineup zero-count observability verified
Date: 2026-12-14
Workflow run: 49359709551
Result: SUCCESS
- matches_seen: 4
- skipped out-of-scope/unclassified: 64
- raw payloads: 10
- league_counts: Premier League 1; La Liga 1; Bundesliga 0; Serie A 2; Ligue 1 0
- raw manifest integrity: 10/10 verified; no SHA-256 mismatch, byte mismatch or missing payload.
- normalized lineups: 3; all PREDICTED_BOTH; rejected 0.
- Supabase ingestion_run_id: 27; submitted 3; inserted 3; duplicates 0.
Interpretation: zero for Bundesliga and Ligue 1 means no eligible target fixtures were present in the 2026-12-14 to 2026-12-16 collection window, not a confirmed provider coverage failure. Scheduled collection continues to capture those leagues when eligible fixtures enter the 48-hour pre-match window.
Phase 1 remains OPEN / HOLD; StrikerAPI Ligue 1 shot xG sample recovery and other final closure gates remain outstanding.
