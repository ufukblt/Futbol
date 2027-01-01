# PHASE 1 — Complete Gap Audit V66

Audit time: 2027-01-01 19:25 Europe/Istanbul (16:25 UTC; Supabase database clock)
Repository: ufukblt/Futbol
Audit base: PR #64 head `123dfa3926b474a14485680bbe301c4ddb6747f9`
Base commit: `b7a2351b227a99da013d9ced08d7b7c2583e12fd`
Audit branch: `v66/phase1-gap-audit-20270101`
Supabase project: `lkxrcrwvcloqdlwyvbdv`

## Executive decision

**PHASE 1: HOLD — NOT COMPLETE. PHASE 2: CLOSED.**

This audit uses current GitHub files, the complete PR #64 diff/changed-file listing, the PR head's GitHub Actions run, Supabase live schema/table counts and read-only SQL aggregates. It does not treat historical report statements as current facts without reconciliation.

No application data, forecast lock, historical prediction, model coefficient, canonical workbook or main-branch file was modified during this audit. A separate V66 audit branch was created from the exact PR #64 head commit.

## Verified repository and CI state

- PR #64 is OPEN, DRAFT, not merged; head `123dfa3926b474a14485680bbe301c4ddb6747f9`, base `main` at `b7a2351b227a99da013d9ced08d7b7c2583e12fd`.
- PR #64 contains 37 changed paths. Its changes include the team identity registry, BSD collector/tests/workflows, source-rights registry, OpenLigaDB alias probe and XGMind ingestion/provenance changes.
- GitHub Actions for the exact PR head returned Python regression workflow run `52036683443`, completed with conclusion `success`.
- Supabase project is ACTIVE_HEALTHY. Relevant tables have RLS enabled.
- The V66 branch is based on the PR head; PR #64 and PR #62 remain unmerged.

## Critical findings

### 1. XGMind live database differs from previous reports

Live Supabase counts:
- Current XGMind match table: 7,756 rows, 7,756 distinct provider match IDs.
- Quarantine table: 918 rows; all 918 source row IDs join to current match rows.
- Non-quarantined current rows: 6,838.
- Current table hash checks: zero missing/invalid source snapshot SHA-256, match payload SHA-256 or Git blob SHA-1.
- Current table source_updated_at missing: zero.
- Snapshot history: 145,577 rows, 7,756 distinct provider match IDs; no missing source snapshot hashes or source_updated_at values in the checked columns.
- Source snapshot manifest: 19 rows, 19 unique source hashes, no missing Git blob or commit SHA.

The main-branch rights registry and V177 report still state 7,684 total, 917 quarantined and 6,767 candidate-clean. Those are stale relative to the live database. The live database currently supports 7,756 / 918 / 6,838. The 72-row increase and one-row quarantine increase require an append/revision reconciliation against the exact source snapshot and manifest. Do not infer that all 6,838 non-quarantined rows are production-eligible.

The database has source_updated_at, not an independently demonstrated per-record capture/observation timestamp. Source update time must not be treated as proof that the value was available before a historical kickoff. Upstream xG provenance and licence remain unresolved.

### 2. Forecast locks: live count differs from V65 report

Live table:
- 504 rows, 504 unique forecast IDs.
- All 504 have locked_at_utc and input_cutoff_utc strictly earlier than kickoff.
- All 504 record hashes pass the 64-character lowercase hexadecimal shape check.
- Model groups: 390 Form V1, 39 Form V2, 75 PitchAPI full Form+xG+Harman.
- Form V2 has 39 records in four leagues: Bundesliga 9, La Liga 10, Premier League 10, Serie A 10; Ligue 1 has zero.
- The rights-audit table has 2,088 audit rows. Its 78 INCLUDE decisions are 39 OpenFootball + 39 StrikerAPI audit rows for the same 39 Form V2 locks, not 78 distinct eligible locks.
- The 390 Form V1 locks are excluded by unresolved canonical workbook row-level provenance, ESPN public endpoint rights and non-commercial Open-Matchday terms.
- The 75 PitchAPI full-model locks are not rights-cleared; PitchAPI internal-only and upstream rights exclusions remain.

Therefore the current verified rights-cleared lock count is **39**, not 100. The 100-lock gate is not met, and the per-league 20 minimum is not met.

### 3. PitchAPI live counts require reconciliation

Live Supabase:
- `pitchapi_match_xg`: 394 rows, 394 unique match IDs, zero missing/invalid match or shot hash, zero missing observed_at.
- `pitchapi_match_xg_quarantine`: 26 rows, 26 unique match IDs.
- Match snapshot history: 1,588 rows, 467 distinct match IDs, zero invalid match hashes and zero missing observed_at.
- Shot snapshot history: 23,142 rows, 370 distinct match IDs, zero invalid shot hashes and zero missing observed_at.
- Lineup snapshots: 587 rows, 86 distinct match IDs; 7 rows show both home and away confirmed; 580 are predicted; all 587 have observed_at earlier than kickoff.
- Six PitchAPI integrity audit records were inspected individually. All six are QUARANTINED for FEATURE_HISTORY_CONTAINS_CONFLICTING_PITCHAPI_SNAPSHOT_HASHES. Their stored record hash matches the integrity audit hash, but the source feature-history conflicts remain unresolved. None was reactivated.
- The seven confirmed-both records are distributed across La Liga (3), Serie A (2) and Premier League (2); Bundesliga (0) and Ligue 1 (0). Their observed_at timestamps precede kickoff by approximately 3m46s to 39m13s. These are historical snapshots and PitchAPI rights remain uncleared, so they are not eligible production evidence.

Previous reports cite 447 historical records, 26 revised IDs, 713 selected-revision shots, 775/775 60-day payload hashes, and 403 lineup snapshots / 53 matches / 6 confirmed-both. These historical cohorts cannot be equated to current table totals without matching their cohort definitions and exact snapshot IDs. The current DB shows 587 lineup rows and 7 confirmed-both rows, so the older 403/6 summary is stale for total table counts. No automatic promotion or reactivation follows from this count change.

### 4. Team identity registry

The V65 branch CSVs independently contain:
- 121 global team IDs.
- 342 aliases.
- 288 memberships: 96 per season for 2024/25, 2025/26 and 2026/27.

Alias source groups are official 2024/25 sources, official 2026/27 sources, OpenFootball 2025/26 and OpenLigaDB Bundesliga 2024/25–2026/27. No provider aliases are present for ESPN, PitchAPI, XGMind, 11footy or BSD. The five-league historical identity system is not complete across 12 seasons. SHA256SUMS.txt is present; the PR-head regression workflow passed, but a new independent byte-level hash recomputation was not performed in this audit session.

### 5. BSD

The V65 authenticated probes verified a bounded sample:
- 15/15 finished matches had shotmaps; 445/445 shots had measured non-null xG.
- Match-level xG vs shotmap xG was within 0.05 in 9/15 only.
- Minute-bucket series vs shotmap was within 0.05 in 15/15.
- Candidate repeated-shot keys appeared in 10/15 matches; no deduplication is justified.
- Upcoming squad sample: 25 fixtures, 50/50 squad endpoints non-empty, 1,488 player rows; 180 injured, 19 doubtful, 14 suspended, 1,275 available.
- Upcoming sample lineups: 13 predicted, 12 missing/partial, zero confirmed XI.
- Squad availability is not yet proven to be first-team/matchday relevant or a point-in-time pre-kickoff state.
- Upstream rights chain and private betting-model use remain unresolved.

BSD remains EXPERIMENTAL / QUARANTINED. Do not use disputed aggregate xG or count BSD records toward lock acceptance.

### 6. Football Charts

The live table `football_charts_match_result_snapshots` contains zero rows. The pipeline and active Edge Function exist, and the table has RLS. Activation still depends on the user-owned `FOOTBALL_CHARTS_API_KEY` GitHub Actions secret. No key was requested or exposed in this audit. The source is cleared only for private personal Form use under its published free terms; it is not a commercial/public-use source and raw redistribution is not permitted.

## Acceptance register summary

| Requirement | Status | Current evidence |
|---|---|---|
| PR #64 isolation and CI | PASS | Open draft, exact head run success |
| Team identity 3-season counts | PASS | 121 / 342 / 288 CSV row counts |
| Team identity 12-season completeness | PARTIAL | Only 3 seasons populated |
| XGMind structural hash integrity | PASS | 7,756 rows; zero hash gaps |
| XGMind source-count reconciliation | FAIL | Live 7,756 vs registry 7,684 |
| XGMind rights / upstream provenance | BLOCKED | Unresolved |
| PitchAPI DB structural hashes | PASS | Match/shot snapshots shape checks |
| PitchAPI historical cohort reconciliation | UNVERIFIED | Report cohorts differ from current totals |
| PitchAPI rights | BLOCKED | Internal-only / upstream rights |
| BSD technical xG aggregate | FAIL | 9/15 within tolerance |
| BSD upstream rights | BLOCKED | Rights chain not established |
| Confirmed XI five-league coverage | FAIL | Only 7 confirmed-both snapshots in current table; league distribution not yet established |
| Structured injury feed with point-in-time evidence | UNVERIFIED | No independent accepted five-league source |
| Football Charts ingestion | BLOCKED | 0 rows; secret-dependent |
| 100 eligible locks | FAIL | 39 eligible; four leagues only |
| Full Form/xG/Harman walk-forward acceptance | UNVERIFIED | No complete common-sample report evidenced |
| Full Phase 1 exit gate | FAIL | Multiple mandatory gates open |

## Safety statement

No writes were made to Supabase or main. No existing forecast locks were changed. No source data was deleted, rewritten, merged or promoted. This branch contains audit deliverables only unless later commits explicitly record a safe isolated repair.

## Final decision

**PHASE 1 HOLD. PHASE 2 CLOSED.**

The immediate work is to reconcile the XGMind 72-row live-vs-report delta, reconcile PitchAPI historical cohorts, audit lock-level rights and league coverage, establish point-in-time lineup/availability evidence, and produce complete model comparison evidence. Do not declare Phase 1 complete until every mandatory exit gate is independently proven.
