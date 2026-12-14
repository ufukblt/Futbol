# V161 — Phase 1 final closeout audit
Date: 2026-12-14
Repository: ufukblt/Futbol
Supabase project: lkxrcrwvcloqdlwyvbdv

## Live data evidence
### StrikerAPI
- Five-league freshness: PASS.
- 2026/27 sampled shot-level xG/PIT xG:
  - Premier League: 8/8 complete both-side ordinary xG and PIT xG.
  - La Liga: 8/8.
  - Bundesliga: 8/8.
  - Serie A: 8/8.
  - Ligue 1: 1/1 targeted recovery sample.
- Total: 33 sampled matches; every sampled match has both-side ordinary xG and xg_point_in_time complete.
- Ligue 1 recovery workflow run 49359913305 succeeded; 33 shot rows; estimated 13 credits; last reported provider balance 87.
- This is sample evidence, not a full-season census. Provider record revisions overwrite prior values; no per-record revision history is available.
- Raw API data remains private. Current StrikerAPI terms allow own-model training and derived forecasts while the account remains open; raw dataset/feed redistribution is prohibited.

### PitchAPI
- PitchAPI verified xG private database currently reports 394 match-level rows and 6,362 shot rows; these are predominantly completed-match observations and must not be misrepresented as historical pre-match feature snapshots.
- 1,007 match xG snapshot rows exist; post-kickoff observations remain ineligible as pre-match inputs.
- PitchAPI lineup table: 22 rows, all predicted/confirmed states retained separately. Current distribution from live reads: Premier League 6, La Liga 6, Serie A 10; no Bundesliga or Ligue 1 rows yet.
- Latest lineup workflow run 49359709551 succeeded: 3 newly inserted predicted-both lineups, raw manifest 10/10 hash integrity, 0 rejected. League window counts: PL 1, La Liga 1, Bundesliga 0, Serie A 2, Ligue 1 0. Zero means no eligible fixture in that window, not a provider coverage failure.
- PitchAPI official terms updated 2026-12-11 permit commercial use, model building and redistribution of API responses. Provider expressly does not claim ownership of third-party competition data and grants no exclusive rights. Registry now records this upstream-rights caveat; no blanket league-rights claim is made.

## Supabase immutable lock audit
Live database query:
- Total genuine immutable forecast locks: 9 / 100 required.
- League counts: Premier League 2/20; La Liga 2/20; Bundesliga 1/20; Serie A 3/20; Ligue 1 1/20.
- All 9 pass basic timestamp ordering and record_sha256 format checks in the database.
- Post-match audit rows: 5.
- No synthetic or backdated locks were created.
- The acceptance target is 100 real prospective locks, at least 20 per league. This cannot be closed by retrospective data or by writing duplicate forecasts.

## Canonical workbook prerequisite
- The required canonical workbook must be available to the private forecast runner through Supabase Storage bucket private-model-vault.
- Live read-only query of storage.objects confirms the bucket currently contains zero objects.
- The connected Supabase action set exposes SQL, migrations and Edge Function deployment, but no Storage object upload action. The workbook cannot be placed in the vault through the available connected action.
- Do not copy the workbook into the public GitHub repository.
- Until the exact canonical workbook is uploaded to the private bucket and runner-side size/SHA-256 are verified, automated lock generation cannot be treated as continuously operational.

## Provider rights and use decisions — registry updated
- StrikerAPI: live authenticated sampled xG/PIT path PASS; own-model training and derived forecasts allowed under active-account terms; raw feed redistribution prohibited; full-season completeness unverified.
- PitchAPI: live private ingestion PASS; provider terms allow commercial use/model building/redistribution, but third-party competition rights are not granted by PitchAPI and remain a separate legal boundary.
- 11footy: CC BY-NC 4.0; non-commercial historical QA only; excluded from commercial training/product use and pre-match PIT.
- Open-Matchday: informational non-commercial fixture/results cross-check only; upstream terms apply; not commercial model training.
- OpenPlay: blocked; no verifiable release asset/checksum in controlled attempts and WhoScored upstream rights unresolved.
- XGMind: 7,601 source rows preserved; 882 quarantined; 6,719 candidate rows remain. Competition identity/upstream rights not fully verified; historical research candidate only, not production.
- Understat: no explicit license verified; research-only candidate, no automated production use.
- Sportmonks legacy workbook export: rights unverified; private legacy archive only.
- Wyscout 2017/18: CC BY 4.0 event dataset; derived xG experiment is experimental only, not promoted.

## Model and feature guardrails
- Form, XGMind, PitchAPI, StrikerAPI and 11footy remain separate namespaces/tracks.
- No xG provider blending; no coefficient changes.
- Post-kickoff xG cannot be reused as historical pre-match evidence.
- Unknown, missing, stale, paginated or unverified fields remain null/UNKNOWN and block only the dependent feature.
- Confirmed XI/injury fields are optional per V88; missing XI/injury evidence does not block an otherwise eligible xG source. Predicted XI is never relabelled confirmed.

## Final decision
PHASE 1: OPEN / HOLD.
PHASE 2: CLOSED.

The remaining closure blockers are not data-source discovery tasks:
1. Canonical workbook must be uploaded by the account owner to the existing private-model-vault bucket (or an authorized upload path must be enabled), then its exact size and SHA-256 verified by the runner.
2. Real prospective locks must accumulate to 100 total and at least 20 per league. Current count is 9; no honest technical shortcut can manufacture the missing 91.
3. Three untouched chronological evaluation windows and league-level score/calibration metrics must run after sufficient genuine locks/outcomes exist.

No retrospective lock backfill, fake lineup, source blending, or coefficient adjustment is permitted.
