# V65 Phase 1 gap-closure checkpoint — 2026-12-27

## Decision

**Phase 1 remains HOLD. Phase 2 remains closed.** This checkpoint records a fresh repository and private-database audit, a fail-closed identity resolver, and an evidence-backed 2026/27 first-team roster seed. It does not certify historical team memberships or source-specific aliases across all seasons.

## Repository safety

- Main branch at audit start: b7a2351b227a99da013d9ced08d7b7c2583e12fd.
- Work branch: phase1/v65-gap-closure.
- PR #62 (The Open Model external benchmark) remains open, draft, unmerged and unchanged.
- PR #63 is open and draft; all work remains isolated from main.
- No main-branch writes, production model changes, coefficient changes, workbook replacement, Supabase migrations or database mutations were made.
- The 529-match canonical archive was not touched.

## Fresh lock inventory

Read-only Supabase aggregation returned 479 total forecast locks:

| Model track | Count | Rights / acceptance interpretation |
|---|---:|---|
| form-v1-last5-chronological-freshness-guard | 390 | Timestamp and hash-format checks pass; excluded from rights-cleared count because original ESPN/Open-Matchday/workbook provenance remains unresolved or non-commercial. |
| form-v2-strikerapi-openfootball-cc0 | 39 | Rights-cleared Form-only historical prospective locks according to the existing V173/V176 audit; 9 Bundesliga, 10 La Liga, 10 Premier League, 10 Serie A, 0 Ligue 1. No new StrikerAPI calls are authorized. |
| pitchapi-free-form-xg-harman50-v1 | 50 | Kept separate; PitchAPI rights remain internal-only/unverified and six integrity quarantines remain. Not counted as rights-cleared. |

The 39 Form-v2 locks were independently re-counted. The 78 observed home/away name strings now have explicit league-scoped aliases to the 2026/27 canonical team registry, but the original lock rows still have NULL home_team_id/away_team_id; the new alias crosswalk does not retroactively mutate or certify those locks:
- 39/39 distinct fixture keys.
- 39/39 satisfy input_cutoff <= locked_at < kickoff.
- 39/39 have 64-character lowercase SHA-256 record hashes.
- 0/39 contain canonical home_team_id and away_team_id values in the lock table.
- Ligue 1 has no Form-v2 lock.

Thus the numerical historical baseline is 39/100, but the five-league distribution and canonical team-ID crosswalk still block the gate. The 390 Form-v1 locks and 50 PitchAPI locks are not added to that count.

## Team identity

No canonical team registry table exists in the current public schema. Provider-specific team IDs in PitchAPI/lock rows are not provider-independent IDs.

This branch now contains:
- canonical_team_registry.py — deterministic, league-independent team IDs from curated country + persistent canonical key;
- exact provider-ID and explicit alias resolution only;
- separate competition-season membership verification;
- fail-closed UNVERIFIED handling for missing, ambiguous or unverified mappings;
- 96 verified 2026/27 club identities, 96 official roster aliases and 96 season memberships;
- 78 additional exact, league-scoped `form-v2-lock-name-crosswalk` aliases covering all 78 team-name appearances in the 39 rights-cleared Form-v2 locks across PL, La Liga, Bundesliga and Serie A. The alias crosswalk is sidecar-only: original forecast lock rows and hashes remain unchanged. Ligue 1 still has no Form-v2 lock.
- 11 regression tests, including complete five-league 2026/27 roster coverage.

| Competition | Canonical clubs | 2026/27 membership |
|---|---:|---|
| Premier League | 20 | Verified from official Premier League 2026/27 club list |
| La Liga | 20 | Verified from official LALIGA 2026/27 club list |
| Bundesliga | 18 | Verified from official Bundesliga 2026/27 club list |
| Serie A | 20 | Verified from official Lega Serie A 2026/27 club list |
| Ligue 1 | 18 | Verified from official Ligue 1 2026/27 standings |
| **Total** | **96** | **Current season only** |

The 2026/27 membership set is not a historical crosswalk. The team registry contains 96 verified current-season teams plus 13 unverified historical Bundesliga candidate identities. The alias registry contains 196 rows: 96 official 2026/27 roster aliases (VERIFIED), 78 exact Form-v2 lock-name crosswalk aliases (VERIFIED), and 22 OpenFootball historical Bundesliga aliases (UNVERIFIED).

A separate CC0 OpenFootball candidate inventory has been generated for 2014/15–2025/26: 1,179 team-season rows across 60 league-seasons (PL 240, LL 240, BL 218, SA 243, L1 238). The latest artifact reports 516 alias suggestions: 444 from VERIFIED aliases, 72 from UNVERIFIED aliases, 0 ambiguous; 663 candidates have no alias. All 1,179 candidate memberships remain UNVERIFIED, with blank canonical_team_id and zero verified historical assignments. Latest artifact: run 52018979714, artifact 17939965977 (90-day retention).

Earlier seasons, promotion/relegation timelines, and source-specific provider IDs still need official season-by-season verification. Existing forecast locks have not been modified; their home/away names must be linked by a separate immutable identity audit before they can be counted as fully canonicalized.

## PitchAPI 60-day shot-xG re-audit

Read-only latest-snapshot query (60-day window ending 2026-12-27 Istanbul time) found 447 distinct match snapshots:

| League | Latest match snapshots | Exact shot payloads with parity |
|---|---:|---:|
| Bundesliga | 81 | 63 |
| La Liga | 94 | 73 |
| Ligue 1 | 72 | 54 |
| Premier League | 100 | 80 |
| Serie A | 100 | 80 |
| **Total** | **447** | **350** |

For the 350 matches with matching exact-hash shot payloads:
- 350/350 shot-count parity;
- 350/350 home/away xG-sum parity;
- 10,138 unique shot rows;
- zero null or negative xG values among recovered shot rows;
- zero hash-format failures.

**New blocker:** 97/447 latest match snapshots have no corresponding shot rows for the exact selected shot_payload_sha256, despite the match snapshot's xg_complete flag being true and non-zero shot totals. These 97 are not certified as shot-xG complete and must remain excluded until the exact payloads are recovered or an append-only audit proves another explanation. Do not overwrite old snapshots. This does not invalidate the earlier V173 pass for its 350 accepted matches; it shows the current 447-match snapshot population is broader than that accepted cohort.

## Lineups and injuries

Current read-only database counts:
- 412 immutable PitchAPI lineup snapshots across 53 distinct fixtures and four leagues;
- 7 distinct fixtures have both home and away sides marked confirmed;
- Bundesliga: 73 snapshots / 9 fixtures, all predicted, 0 confirmed-both;
- La Liga: 87 snapshots / 11 fixtures, 3 confirmed-both;
- Premier League: 159 snapshots / 21 fixtures, 2 confirmed-both;
- Serie A: 93 snapshots / 12 fixtures, 2 confirmed-both;
- Ligue 1: 0 snapshots / 0 fixtures;
- predicted lineups remain separate and do not count as confirmed;
- no structured, rights-cleared injury/availability/suspension table is present.

Added `PHASE1_V65_SOURCE_RIGHTS_AND_LINEUP_MATRIX_2026-12-27.md`, a five-league official-source matrix and rights assessment, plus `templates/manual_lineup_injury_evidence.csv` and a fail-closed validator. Official match-centre/team-sheet evidence is the free fallback; media/editorial probable XIs stay PREDICTED_LINEUP, injury reports remain CONFIRMED_INJURY only when the club/league explicitly confirms them, and unknowns stay UNKNOWN.

No absence is inferred from missing reports. API-Football Free, Highlightly, ESPN unofficial endpoints and FotMob/SofaScore scraping remain excluded or research-only under the V174 rights decision. StrikerAPI remains no-new-calls due the user's cost constraint. Official league/club match centres are a manual evidence fallback only.

## XGMind / 11footy / OpenPlay separation

Fresh read-only Supabase checks:
- XGMind current match table: 7,684 rows / 7,684 unique provider match IDs; 7,684/7,684 match-payload hash fields and source-snapshot hash fields are valid 64-character lowercase SHA-256 strings; 0 invalid fields.
- XGMind snapshot history table: 99,221 rows across 7,684 matches; provider column contains only `xgmind_public_archive`; 99,221/99,221 source-snapshot hash fields are valid 64-character lowercase SHA-256 strings.
- Candidate-clean: 6,767 rows. Quarantine: 917 rows, all `LEAGUE_COMPETITION_MISMATCH_KNOWN_FOREIGN_CLUB`.
- This is a fresh field/hash-format and namespace check. The earlier full transfer audit recomputed and verified the 7,684 payload hashes; this read-only SQL did not recompute all historical payload bytes. No records were moved, merged, or modified.
- 11footy remains a separate CC BY-NC 4.0 source and is not present in the XGMind provider namespace. No XGMind/11footy merge.
- OpenPlay release/mirror, download hash and WhoScored upstream rights remain unresolved; no production ingestion.

## Sources and ingestion

- Football Charts: official terms explicitly permit free-key personal/private projects, indefinite storage in the user's own database, pre-kickoff fixture/probability locks, private-model training and combining with other data such as CC0; attribution is required and raw responses/substantial extracts cannot be redistributed. Free key: current + previous season, 200 requests/day (100 until email confirmation), 60 requests/minute. The free tier has no xG, shots, lineups or injury data. Isolated append-only Form pipeline is deployed; Actions secret is not connected and the snapshot table has 0 rows. No live ingestion has run. The V65 branch now safely skips scheduled runs if the secret is absent, spaces league requests, retries transient GET errors, does not retry HTTP 429, rejects future kickoffs, and does not automatically retry the append-only POST.
- Football-Data.org: V178 documentation-only probe; key not connected, live probe not run, and private model-training/storage/betting-derived use requires written clarification.
- XGMind: 6,767 candidate-clean rows remain in private storage; 917 foreign-competition rows remain quarantined. Upstream source provenance and record-level point-in-time evidence remain unresolved; research-only.
- 11footy: keep separate under CC BY-NC 4.0; no commercial promotion.
- OpenPlay: release asset/mirror and WhoScored upstream rights remain unresolved; no production ingestion.
- PitchAPI: internal-only/unverified betting integration rights remain unresolved.

## Bundesliga and walk-forward

The latest OpenFootball multi-season run (Actions run 52017128821) retrieved 21,589 fixtures/results across 60 season files from 2014/15 through 2025/26. The Form-only validation used 21,042 eligible results and passed three contiguous chronological date-cluster windows across all five leagues. Bundesliga contributed 3,581 eligible matches across windows of 1,193 / 1,195 / 1,193; same-day fixtures were not split across windows. This closes the historical Form-cohort volume and three-window gate, but it is not by itself an official-source cross-check for every historical season.

The latest source-rights registry now records the current 2026/27 Bundesliga reconciliation as 126 finished OpenLigaDB results matched 126/126 against ESPN on exact fixture/date/home/away/score, with 0 unresolved and 0 score conflicts. 38 verified missing results were appended only to a temporary QA copy; the canonical workbook was not changed. This closes the previously reported current-season 37-unresolved issue. OpenLigaDB is an ODbL community source and ESPN is an independent cross-check, not the official Bundesliga data authority.

The historical 2014/15–2025/26 Form cohort passes three windows. If Phase 1 requires official-source result reconciliation for every historical season, that wider season-by-season check remains open. Final acceptance still requires source rights and point-in-time provenance, the prospective lock gate, provider-specific team ID crosswalks, and a common-cohort independent comparison.

## New branch implementation and CI

- Added canonical identity resolver and populated 2026/27 official roster files.
- Added a CC0-derived historical team-season candidate builder and artifact workflow (1,179 candidates; no automatic canonical assignments).
- Added read-only GitHub Actions identity and historical candidate test workflows.
- Identity + Football Charts safety workflow run 52018476072: success (18 tests; 96 teams, 96 official aliases and 96 season memberships; registry PASS; StrikerAPI no-schedule guard PASS).
- Existing Python regression workflow run 52018476063: success, including current and multi-season OpenFootball five-league validation (21,042 eligible results; 3 chronological windows) and historical candidate generation.
- Historical membership candidate workflow run 52018476226: success; generated 1,179 CC0 candidate rows, 444 exact-name suggestions, zero verified historical canonical assignments.
- No database schema migration is applied.
- No user secret or paid provider is used.
- The legacy StrikerAPI workflow's monthly schedule was removed on this branch and all provider calls now require the explicit repository variable ENABLE_STRIKERAPI_PAID_CALLS=true. The main branch remains unchanged until PR #63 is merged; its existing monthly schedule is therefore still active until then.

## Bundesliga historical identity candidates

The multi-season OpenFootball inventory surfaced 24 distinct Bundesliga source-name variants that were not covered by the current-season alias set. A fail-closed curated candidate set has now been added:
- 13 additional country-scoped canonical team IDs for historical clubs absent from the 2026/27 roster (all status UNVERIFIED);
- 22 exact Bundesliga source-name aliases, including alternate spellings and historic club labels (all status UNVERIFIED).

A parser defect was also found in Bundesliga 2024/25: the trailing `[awarded]` token caused one forfeit result to be split into fake team names. The parser now strips only that terminal marker, preserves the actual home/away teams and score, and adds `result_status=AWARDED`. The five awarded results across the 60 source files are excluded from Form training/evaluation, while their fixture participation remains in the source candidate inventory. After correction, Bundesliga 2024/25 has exactly 18 team names in the source inventory; no combined fixture string or `[awarded]` pseudo-team remains.

These are candidate identities only. They do not assert official historical membership, promotion/relegation dates, or full-season participation. The historical inventory builder surfaces verified-alias candidates and unverified-alias candidates separately; it never writes a canonical ID for a historical row until independent season-specific evidence is available.

## Historical team/season inventory — new implementation

A read-only build step now runs after the pinned 60-file OpenFootball 2014/15–2025/26 collection. The latest candidate artifact (Actions run 52019451738; artifact CSV SHA-256 `8f1524abe8a2cf6b4ce999d8f33c2c0537343afa9be82d8f81e34e655ae048eb`; summary JSON SHA-256 `59f9cc65c45514bf5e189a7db0cfaf9f0526a82d1e0577b7a5bc0624845f2877`) contains 1,170 league/season/team-name rows across 12 seasons and all five leagues.

- 516 exact alias suggestions: 444 from VERIFIED current-season aliases and 72 from UNVERIFIED historical aliases.
- 654 rows have no alias candidate; 0 ambiguous aliases.
- Canonical historical assignments: 0; all 1,170 membership candidates remain UNVERIFIED until season-specific independent evidence is added.
- Bundesliga contributes 216 team-season rows across 12 seasons; each season has 18 source team names after the awarded-result parser correction.
- The inventory is a curation queue, not a historical verification claim. No 529-match or model data is changed.

## 06:15 Istanbul PitchAPI transfer schedule

The workflow is configured with cron `15 3 * * *`, equivalent to 06:15 Europe/Istanbul. At the audit time 2026-12-27 01:48:52 Europe/Istanbul (UTC+3), the next 06:15 run had not yet occurred. The latest observed scheduled PitchAPI run was 2026-12-25 17:03 Istanbul and failed before lock storage; the pipeline summary showed 0 new locks, 0 ready xG features, 29 unresolved team IDs, and 496 stale feature rejections. No 06:15 transfer completion is claimed. The V65 branch fixes the workflow's undefined `root` reference and ensures no-match/no-completed-match windows skip the hash audit rather than treating an empty lock payload as a successful verification. Static guard tests are included.

## GitHub Actions security sweep

A scan of all 34 workflow YAML files found four workflow permission/write issues:
- daily-free-snapshot.yml was scheduled four times daily and committed hash-only evidence directly to main. V65 changes it to contents:read and a 30-day Actions artifact.
- pitchapi-live-verification.yml was scheduled daily at 06:15 Istanbul and committed a sanitized summary to main. V65 changes it to contents:read and artifact-only; also fixes its root/no-match bug.
- openplay-release-audit.yml committed a sanitized aggregate to main on push/manual runs. V65 removes the commit/push and retains the report as an artifact.
- phase1-11footy-release-audit.yml had contents:write despite no git push; V65 reduces it to contents:read.

The only remaining workflow with direct main write on the V65 branch is phase1-sanitize-public-data.yml. It is an emergency security sanitizer that removes raw provider exports, XGMind scorecards, forecast locks and post-match audit values from public main; it is push/manual-only, not scheduled. It was deliberately preserved as a privacy safeguard rather than disabled without a replacement.

Other scheduled workflows reviewed:
- PitchAPI lineup snapshots: 06:45, 12:45, 18:45, 00:45 Istanbul; no direct main writes.
- XGMind archive ingest: 06:17 Istanbul; separate provider namespace, no direct main writes.
- Football Charts Form ingest: 09:25 Istanbul; safe skip without secret, no direct main writes.
- StrikerAPI monthly workflow: main still has 09:15 Istanbul on day 1; V65 branch removes the schedule and requires ENABLE_STRIKERAPI_PAID_CALLS=true.

All V65 workflow permission changes are branch-only. Main remains unchanged until PR #63 is reviewed/merged. Full scan notes are in PHASE1_V65_WORKFLOW_SECURITY_AUDIT_2026-12-27.md.

## Remaining Phase 1 gates

1. Independently verify the 1,170 historical team/season candidates and promotion/relegation timelines; only the 96 2026/27 memberships are currently VERIFIED.
2. The 39 Form-v2 lock names now resolve through verified aliases; create a separate append-only identity audit for those 39 locks without modifying the original rows, and ensure future lock ingestion writes canonical IDs directly. Provider-specific external team IDs and historical season mappings remain open.
3. Reconcile all 447 current 60-day match snapshots; recover/resolve the 97 exact-hash shot payload gaps.
4. If official-source cross-check is required for every 2014/15–2025/26 Bundesliga season, complete that season-by-season reconciliation; current 2026/27 126/126 OpenLigaDB/ESPN check and three-window Form validation already pass.
5. Obtain the user's Football Charts API key through GitHub Actions Secrets, then verify five-league ingestion; do not request the key in chat.
6. Build at least 61 additional eligible prospective Form-only locks, including at least 20 Ligue 1 locks and satisfying the minimum-per-league target, using only rights-cleared free sources. The existing 39 are the current baseline; no synthetic or retrospective locks count.
7. Keep xG/Harman lock acceptance separate until a current PIT xG source is both operationally complete and rights-cleared.
8. Improve confirmed-XI coverage to all five leagues and establish structured injury/availability evidence or keep those features explicitly UNKNOWN.
9. Extend three-window walk-forward beyond Form-only: independently evaluate xG, Harman and calibrated team-strength Poisson on a common eligible match cohort; compare The Open Model separately on its shared 1X2 cohort; include scoreline log loss, exact-score, Top-3/Top-5, within-one-goal, Goal MAE and bootstrap intervals.
10. Preserve all old locks, six quarantine records, source snapshots, 529-match archive and model tracks.

**Closeout decision: HOLD.** This checkpoint is not a Phase 1 completion certificate.
