# PHASE 1 execution plan — V88
Date: 2026-12-14
Status: ACTIVE — Phase 2/3 remain blocked until objective acceptance gates pass.

## Scope decisions
- Five leagues: Premier League, La Liga, Bundesliga, Serie A, Ligue 1.
- Confirmed starting XI and injury/availability fields are OPTIONAL. Their absence must not block Phase 1 or exclude an otherwise valid xG source.
- No continuous live xG polling is required.
- Preserve the canonical 529-match workbook and all existing forecast locks. No backdating, synthetic locks, imputation, provider blending, or coefficient changes.
- Keep Form, XGMind, 11footy, PitchAPI, OpenPlay and StatsBomb provider/model tracks separate.
- Blank/unknown/unverified values remain null/UNKNOWN, never zero.
- Only use data with source identity, retrieval timestamp, source hash/checksum, match identity and rights status.

## Workstream 1 — OpenPlay historical candidate
1. Recheck official release metadata and asset availability for data-v0.1.0.
2. Resolve the known 404/access failure before enabling importer; do not repeatedly call a dead release endpoint.
3. Verify the exact dataset licence, attribution, upstream provenance and commercial/model-training rights. CC-BY claim alone is not sufficient if upstream rights are unclear.
4. Download only after access and rights checks pass; verify checksums.json against every downloaded asset.
5. Audit release scope, five competition codes, seasons, match statuses, data_issues and row counts.
6. Prepare team-level xG/npxG/shot counts only from valid paired home/away rows. Keep provider xG model label and source scraped_at.
7. Match against the canonical 529 archive using league, date, home/away identity and explicit aliases; ambiguous matches remain unresolved.
8. Publish a sanitized report: rows downloaded, hash result, league/season coverage, matched/unmatched/ambiguous counts, xG missingness and known issues. No raw provider payloads in public GitHub.

Acceptance: successful release access; checksum pass; rights status approved for intended use; exact match crosswalk; independently reproducible ingestion; no data leakage or overwrite of the 529 workbook.

## Workstream 2 — independent xG source tracks
1. PitchAPI: retain its successful live shot-xG pilot evidence, but keep quota-aware and internal-only pending written clarification of upstream/model-training/betting integration rights.
2. XGMind: preserve public archive and existing workbook source as separate tracks; verify coverage/freshness and 72-hour policy independently.
3. 11footy: retain non-commercial research only under CC BY-NC 4.0; do not use in commercial product or blend with other sources.
4. StatsBomb: selected-competition historical control only; do not claim five-league completeness.
5. Understat / Football Charts / Sports Data Vault: remain candidates until access, coverage, price and rights are verified.
6. BSD: do not promote until authenticated live probe succeeds and quota/rights are documented.
7. For every provider, record: competitions, seasons, latest match date, xG/xGA, npxG, shot-level xG, penalties, set pieces, API/access method, quota, terms, model training, redistribution, raw storage and retrieval timestamp.

Acceptance: a provider-specific source registry with evidence URLs, exact status (VERIFIED / PARTIAL / UNKNOWN / BLOCKED), and no unsupported coverage or licence claims.

## Workstream 3 — canonical archive reconciliation
1. Run canonical workbook integrity audit on the exact private workbook.
2. Preserve 529 rows and original columns/provenance; no replacement or in-place source blending.
3. Build provider-specific match crosswalks with explicit aliases only.
4. Report exact, ambiguous, unmatched and duplicate match keys per league and season.
5. Compare home/away xG, npxG and shots where available; report MAE, correlation, bias and missingness by provider and league.
6. Keep shot-level fields unavailable where the provider only supplies aggregate xG.

Acceptance: archive integrity unchanged; crosswalk reproducible; every discrepancy traceable to provider/match; no fuzzy auto-match.

## Workstream 4 — time integrity and source quality
1. Normalize all retrieval times to UTC with original timezone retained.
2. Distinguish match date, provider publication/scrape time, retrieval time and kickoff time.
3. Reject post-kickoff observations from pre-match inputs.
4. Keep historical post-match xG strictly in retrospective evaluation, not as pre-match snapshots.
5. Generate league × provider × field coverage/freshness/missingness reports.
6. Keep lineup/injury/availability as optional fields; missing values do not invalidate the xG record.

Acceptance: automated leakage tests pass; every included pre-match feature has observed_at < kickoff; unknown timestamps are ineligible for pre-match use.

## Workstream 5 — model and lock validation
1. Preserve Form, XGMind-xG, PitchAPI-xG and Harman50 separately.
2. Do not change coefficients during Phase 1.
3. Retain existing retrospective audits but label them retrospective; they cannot prove prospective calibration.
4. Accumulate at least 100 genuine immutable prospective locks, at least 20 per league, only when eligible pre-match inputs and source hashes exist.
5. Never backfill or relabel historical locks as prospective.
6. Run chronological walk-forward evaluation with at least three untouched windows and league-level coverage.
7. Report exact score Top-1/Top-3/Top-5, within-one-goal, scoreline NLL, 1X2 log loss/accuracy, Brier, goal MAE and calibration/uncertainty.
8. Do not promote a model unless the predeclared acceptance thresholds and uncertainty tests pass.

Acceptance: 100 genuine prospective locks; three valid chronological evaluation windows; all metrics reported by model and league; no post-kickoff leakage; reproducible audit manifest.

## Workstream 6 — automation and private storage
1. Diagnose the main daily workflow's zero-job failures from exact run metadata; do not use no-op pushes.
2. Keep public GitHub free of canonical workbook, API keys and raw provider payloads.
3. Upload canonical workbook to the private Supabase vault only through the approved private path; verify exact size and SHA-256 before use.
4. Keep PitchAPI quota guard; do not retry inside a confirmed exhausted quota window.
5. Reconcile scheduled runs, job logs, manifests and Supabase row counts after each execution.
6. Keep the xG polling workflow disabled unless explicitly needed for a bounded verification.

Acceptance: scheduled workflow produces real successful jobs; private workbook fetch passes size/hash; source snapshots are append-only and auditable; no secrets or private workbook enter public repository.

## Execution order and stop rules
1. Verify current repository/workflow/database state.
2. Resolve OpenPlay release access and rights; then run historical ingestion and 529 crosswalk.
3. Reconcile XGMind/PitchAPI/11footy provider tracks and rights.
4. Fix only proven automation defects and run regression tests.
5. Complete time-integrity, archive and model validation.
6. Close Phase 1 only when all required acceptance gates are supported by actual artifacts and logs.

Stop a source immediately on unresolved rights, checksum mismatch, schema drift, quota exhaustion, ambiguous match identity or timestamp leakage. Record the failure and use an independent alternative; never fabricate a passing result.

## Current blockers at plan creation
- OpenPlay data-v0.1.0 release metadata and release page are now publicly discoverable (26,536 in-scope matches; 669,404 shots with xG; CC-BY-4.0 declared). However, this session has not downloaded release assets or verified their checksums, and upstream WhoScored rights remain unresolved. The collection workflow is manual-only; ingestion remains disabled pending a real asset/checksum and rights audit.
- PitchAPI quota has been exhausted in prior runs; cause outside scheduled workflows remains unknown.
- PitchAPI model-training/upstream rights need written clarification.
- Historical xG source comparison against the 529-match archive has not yet been evidenced as complete.
- The last closure audit reported 9 prospective locks, not 100; re-query current DB before acting.
- Main daily workflow zero-job failures and private canonical workbook upload/fetch remain separate operational checks.
- Confirmed XI and injury data are optional and are not Phase 1 closure blockers under the user's latest scope decision.
