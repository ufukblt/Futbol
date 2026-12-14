# V160 — StrikerAPI Ligue 1 recovery PASS
Date: 2026-12-14
Workflow run: 49359913305
URL: https://github.com/ufukblt/Futbol/actions/runs/49359913305
Job conclusion: SUCCESS

Observed:
- Ligue 1 2026/27 events freshness: fresh
- Last provider update: 2026-12-14T18:05:22.933Z
- One completed league-stage fixture sampled
- Shot rows: 33 (home 27, away 6)
- Ordinary xG complete for both sides: true
- xg_point_in_time complete for both sides: true
- Estimated credits used: 13 / hard cap 20
- Provider remaining-credit header observed: 87
- Raw payloads published: false

Interpretation:
This closes the targeted Ligue 1 smoke/recovery gap. It does not prove full-season or all-match completeness; sample size is one match. Across the earlier 8-match samples in Premier League, La Liga, Bundesliga and Serie A plus this Ligue 1 one-match recovery, all five target leagues now have live shot-level xG and PIT xG evidence. Do not claim 33/33 Ligue 1 season coverage.

Phase 1 remains OPEN / HOLD pending remaining non-StrikerAPI gates: full provider rights and source independence matrix, robust source timestamps/hash manifests in forecast feature snapshots, sufficient real immutable pre-kickoff prediction locks and audits, player/team identity crosswalk validation, and the 11footy current-season stale/incomplete quarantine decision. Phase 2 remains closed.
