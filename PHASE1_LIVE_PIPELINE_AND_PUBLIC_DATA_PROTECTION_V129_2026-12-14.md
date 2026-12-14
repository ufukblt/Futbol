# V129 — Phase 1 live-source validation, public-branch data protection and remaining closure gates
Audit date: 2026-12-14 UTC
Repository: ufukblt/Futbol
Current main commit: `51d7a98288cb5f50a6ec8bc52d0e67c0f057bedb`
Status: PHASE 1 ACTIVE / HOLD. No Phase 2/3 transition.

## 1. Live five-league pipeline smoke test
Workflow run: https://github.com/ufukblt/Futbol/actions/runs/49314735123
- Open-Matchday: 15/15 expected files fetched.
- ESPN scoreboard: 75/75 requests fetched; 53 events.
- ESPN summaries: 4/4 selected events fetched.
- Cross-source fixture reconciliation: 53/53 matched.
- Normalized fixture universe: 1,752 fixtures.
- Normalized observations: 11,114; orphan observations: 0.
- Five-league field-quality report: 165 league/source/field groups.
- All smoke steps passed. Raw payloads and row-level normalized files were deleted before the sanitized summary artifact was uploaded.
- Artifact: `phase1-live-snapshot-smoke-summary`, ID `16764029565`, SHA-256 `8fb5b9df9d077f5f84891b4193d901abfa936ce0c31c7e1c55b4b12cb858e641`.

### Live feature availability
- Confirmed starting XIs: zero verified in this snapshot. Four candidate ESPN summaries were skipped because team rosters were incomplete.
- Injuries: all five ESPN league endpoints returned `EMPTY_UNVERIFIED`; explicit injury records = 0. This is UNKNOWN, not a clean bill of health.
- xG: not in the normalized Open-Matchday/ESPN source set. PitchAPI data remain a separate namespace; earlier audit established that captured PitchAPI xG rows were post-kickoff and therefore excluded from pre-match features.
- Odds and odds movement: no cleared source present.
- Suspensions and probable lineups: no independently verified source present.
- Missing values remain null/UNKNOWN; no imputations or inferred absences.

## 2. OpenPlay retrieval state
Workflow run: https://github.com/ufukblt/Futbol/actions/runs/49314602050
- Workflow now succeeds while explicitly recording `BLOCKED_UPSTREAM_ASSET_404`.
- The configured `checksums.json` release asset URL returned HTTP 404.
- No OpenPlay data bytes were downloaded, checksum-verified or ingested.
- The release advertises shot-level xG, but its upstream source/rights chain remains unresolved; do not count it as a usable source.

## 3. Public repository data-protection correction
The repository is public. Earlier daily workflows had committed raw Open-Matchday/ESPN snapshots, row-level reconciliation and normalized exports. That was not an acceptable default while the source rights were not cleared for redistribution.

Actions completed:
- Added `.gitignore` rules for raw snapshots, normalized exports, workbooks, Parquet and ZIP data.
- Updated the daily workflow so future runs create hash-only source evidence, remove raw row-level data before the commit, and do not publicly commit XGMind scorecards.
- XGMind draft locking is now explicitly held until archive rights, upstream xG provenance and point-in-time requirements are cleared.
- Added a one-time sanitization workflow and removed 6,288 tracked files from the current public `main` branch across:
  - `data_snapshots/`
  - `espn_snapshots/`
  - `espn_summary_snapshots/`
  - `reconciliation_reports/`
  - `normalized_data/`
  - `xgmind_scorecard/`
- Sanitization workflow: https://github.com/ufukblt/Futbol/actions/runs/49315458980
- Result: success. A fresh recursive tree check confirms zero remaining files in those six paths at current `main` HEAD.
- Python regression tests passed on the latest code changes before the deletion-only sanitization commit.

Important residual:
- Earlier Git commits still contain the old files in repository history. The current public branch no longer contains them, but a complete historical purge would require rewriting Git history and force-pushing. That is deliberately not done without explicit owner approval because it changes commit IDs and can disrupt existing clones/forks.

## 4. Workflow notification and stability changes
- Daily snapshot push trigger guard succeeds; ordinary pushes skip the data-collection job as intended.
- OpenPlay HTTP 404 is now recorded as a blocked source state rather than a failed CI run/email.
- Python regression workflow passed on the recent code commits.
- The next scheduled/manual full daily snapshot execution has not yet verified the revised hash-only commit path; the push guard is not a substitute for a full scheduled run.

## 5. Rights register correction
The source registry now reflects:
- XGMind full 25,596-row archive: `RIGHTS_UNVERIFIED_UPSTREAM_PROVENANCE_UNVERIFIED`, restricted research only. README CC BY badge is not sufficient because the GitHub repository metadata reports no detected license file and the upstream xG provider/rights chain is not named.
- OpenPlay: upstream asset 404 and rights/provenance unresolved.
- Open-Matchday: non-commercial only; no commercial production or raw republication.
- API-Football Free: 100 requests/day and injury/lineup endpoints are advertised, but it remains conditional. Its terms do not provide an explicit model-training grant and warn that betting/media uses may require additional rights. No API key is connected.

## 6. Remaining hard closure blockers
1. Canonical workbook private storage: the 529-match workbook has known SHA-256 `20d12d701f64a0117461baedb4227410a090c152de518a07169cceed56e936d2`, but runner-side fetch/hash verification is still not completed. The connected Supabase toolset has no Storage object-upload action. The workbook must be uploaded to the existing private `private-model-vault` bucket via the authorized Supabase Dashboard path; do not place it in public GitHub.
2. Five-league confirmed/probable lineups, injuries and suspensions: no currently verified complete source. API-Football remains conditional on a real key and written rights clarification.
3. Point-in-time xG: no source yet proves `observed_at_utc < kickoff_utc` for five-league pre-match xG observations. Post-match PitchAPI xG remains excluded.
4. Odds: opening/closing odds and timestamped movement are missing. Do not infer or fabricate.
5. Prospective validation: historical tests do not substitute for genuine locks. Earlier V91 audit recorded 9 genuine prospective locks; closure still requires at least 100 unique genuine pre-kickoff locks (minimum 20 per league) and three untouched chronological evaluation windows.
6. Prospective model metrics: scoreline NLL, Top-1/Top-3, 1X2 log loss, Brier, Goal MAE, calibration and uncertainty intervals must be reported by league/window. Form, xG and Harman remain separate; no coefficient changes or blending.
7. Full scheduled snapshot run after the public-branch sanitization change: pending.

## 7. Decision
- Historical XGMind match/result identity: PASS WITH EXPLICIT EXCEPTIONS (V125).
- XGMind five-league row population and foreign-label quarantine: PASS (V126).
- Live five-league keyless fixture/result collection and reconciliation smoke test: PASS for the 2026-12-14 run.
- Public branch raw-data exposure at current HEAD: mitigated; Git history still contains older copies.
- XGMind xG accuracy, upstream provenance, license and pre-kickoff timing: NOT VERIFIED.
- Confirmed lineup/injury/suspension and odds coverage: NOT MET.
- Canonical workbook private fetch/hash: NOT VERIFIED.
- 100 prospective locks / 3 untouched windows: NOT MET.
- Production approval: NO.
- Phase 2/3: CLOSED.

No model coefficients were changed, no source providers were blended, and no missing field was converted to a fabricated value.
