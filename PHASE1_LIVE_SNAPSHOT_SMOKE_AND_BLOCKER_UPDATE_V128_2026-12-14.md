# V128 — Live five-league snapshot smoke test and blocker update
Audit date: 2026-12-14 UTC
Repository: ufukblt/Futbol
Status: DATA PIPELINE SMOKE TEST PASS; PHASE 1 REMAINS ACTIVE/HOLD.

## 1. Live smoke test executed successfully
Workflow: https://github.com/ufukblt/Futbol/actions/runs/49314735123
Commit: `f3f7d9f52d327d8b2412aa71c74e01b6a8ea2fb3`
Artifact ID: `16764029565`
Artifact SHA-256: `8fb5b9df9d077f5f84891b4193d901abfa936ce0c31c7e1c55b4b12cb858e641`

All live collection, reconciliation, normalization, lineup extraction, injury-feed audit and quality-report steps completed successfully. Raw provider payloads and row-level normalized exports were deleted from the runner before artifact upload; only a sanitized summary was retained.

### Verified run counts
- Open-Matchday: 15/15 expected files fetched; 0 unavailable.
- ESPN scoreboard: 75/75 requests fetched; 53 events.
- ESPN event summaries: 4/4 selected events fetched; 0 unavailable.
- Independent fixture reconciliation: 53/53 matched.
- Normalized fixture universe: 1,752 fixtures across five leagues.
- Normalized observation rows: 11,114.
- Orphan observation rows: 0.
- Provider/source quality report: 165 field/league/source groups generated.
- Lineup extractor: four candidate event summaries skipped for `INCOMPLETE_TEAM_ROSTERS`; no confirmed XI was falsely emitted.
- ESPN injury endpoint: all five leagues returned empty/unverified structures; explicit injury records = 0. These remain UNKNOWN, not "no injuries".

### Season scope and results currently present
Normalized expected fixture counts:
- Premier League 380
- La Liga 380
- Bundesliga 306
- Serie A 380
- Ligue 1 306

Current completed-result counts in the Open-Matchday source snapshot:
- Premier League 147
- La Liga 159
- Bundesliga 116
- Serie A 146
- Ligue 1 124

Open-Matchday shot/corner/foul/card stats are available for subsets of completed fixtures, with observed coverage around 93–96% in the league-level report. They are not complete enough to impute missing values.

### Field blockers confirmed by live data
- Confirmed starting XI: 0/5 league fixture universe in this snapshot.
- Injury observations: 0; all five ESPN league endpoints are `EMPTY_UNVERIFIED`.
- xG: separate PitchAPI namespace/private store; not part of this Open-Matchday/ESPN normalized CSV. Existing PitchAPI xG observations remain post-kickoff and are excluded from pre-match model features.
- Odds / odds movement: disabled optional source; not present in this live run.
- Probable lineups and suspensions: manual source missing; remain UNKNOWN.
- These absences must block any feature-dependent prediction; no zeros or inferred healthy/available status are inserted.

## 2. OpenPlay probe no longer creates false failure notifications
Workflow: https://github.com/ufukblt/Futbol/actions/runs/49314602050
Result: SUCCESS with explicit status `BLOCKED_UPSTREAM_ASSET_404`.
Artifact ID: `16766945844`
Artifact SHA-256: `0bf619dd67ea0d6fe74e63bc0b9c9449cb3e84245a710e8002fac2780e2b5021`

The release page advertises tag `data-v0.1.0`, but the direct asset URL for `checksums.json` returns HTTP 404. The workflow now records a blocked state and uploads a small manifest instead of treating an unavailable upstream asset as an ingest failure. No OpenPlay data bytes were downloaded, checksum-verified or imported. Do not count this as data ingestion.

OpenPlay source documentation advertises shot-level xG and 2014/15–2025/26 five-league coverage, but its README points to WhoScored match pages and does not resolve upstream redistribution rights. Even if assets become reachable, rights/provenance review remains necessary before production use.

## 3. Regression and workflow stability
- Python regression suite: successful on the same commit as the OpenPlay probe repair.
- Daily five-league snapshot push guard: successful; snapshot collection was skipped for push events as intended.
- Historical result reconciliation: successful (V125).
- XGMind full-source population reconciliation: successful (V126).
- XGMind rights/provenance reassessment: HOLD (V127).

## 4. Next execution order
1. Resolve private canonical workbook transfer: upload the existing canonical workbook to Supabase `private-model-vault` using the project's authorized private Storage path, then verify runner-side SHA-256 equals `20d12d701f64a0117461baedb4227410a090c152de518a07169cceed56e936d2`. The current connected Supabase toolset has no Storage object-upload action; no public GitHub copy is permitted.
2. Find an independently licensed, five-league current-season lineup/injury/suspension source. ESPN empty responses do not qualify. API-Football's free tier advertises 100 requests/day and injuries/lineups, but its terms do not grant clear betting/model-training rights; keep conditional until written clearance.
3. Establish genuine pre-kickoff xG observations with `observed_at_utc < kickoff_utc`; never reuse post-match PitchAPI xG.
4. Establish opening/closing odds only if a free, rights-cleared source is found; otherwise keep the feature explicitly missing and do not invent odds movement.
5. After the workbook is fetchable and all source gates pass, continue genuine prospective locks to at least 20 per league / 100 total, then three untouched chronological validation windows.

## 5. Phase 1 decision
- Live keyless fixture/result pipeline and normalizer: PASS for this smoke run.
- Independent scoreboard identity reconciliation: PASS for 53/53 matched events in this run.
- Field completeness for all pre-match features: FAIL / UNKNOWN.
- XGMind xG accuracy, point-in-time evidence and rights: NOT VERIFIED.
- OpenPlay assets: BLOCKED_UPSTREAM_ASSET_404.
- Canonical private workbook runner fetch/hash: NOT VERIFIED.
- 100 prospective locks and three untouched windows: NOT MET.
- Production promotion and Phase 2/3 transition: NOT APPROVED.

No model coefficients changed. No providers blended. No raw source data were published by this smoke test.
