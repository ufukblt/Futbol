# V64 Phase 1 Remediation Log

**Status: PHASE 1 PARTIAL / HOLD.** This document records verified causes and bounded remediation. It does not authorize Phase 2, merge, deployment, model promotion or changes to the canonical 529-match workbook.

## 1. OpenFootball independent score source — still blocked by upstream content

### Open-Matchday primary-feed build freshness — strengthened

The primary collector now fetches the upstream `build_summary.json` in addition to the 15 league CSVs. It validates the season and timezone-aware `generated_utc`, records the summary SHA-256, build age, per-league latest result date and upstream fixture/result counts. A fresh download timestamp cannot make a stale upstream build fresh.

The normalized adapter carries this upstream content timestamp and digest onto each fixture. Provider target selection and independent score reconciliation now require both the local snapshot and upstream build content to be fresh (72-hour maximum) and provenance-backed. Missing/unknown metadata blocks those operations rather than silently falling back to retrieval time. The per-league `latest` result date is retained as context; it is not treated as stale solely because a league had no recent completed fixture.


The collector already uses the upstream file's last-commit timestamp, not the time at which this repository downloaded the file. That is the correct freshness rule. Downloading a stale file today must not make it fresh.

The upstream OpenFootball README explains that the generated JSON mirror is refreshed daily, but the upstream Football.TXT source repositories are not automatically refreshed daily. A recent repository-wide commit is therefore not evidence that each league-season file contains current results. The current 2026/27 Premier League text fixture file contains the 12 December matchday fixtures without final scores. The current file is not eligible to verify those scores merely because its URL responds.

Decision:
- Keep OpenFootball as a CC0/public-domain independent cross-check when the individual season file is genuinely current.
- Keep stale/unknown league files ineligible.
- Do not substitute retrieval time, repository-wide latest commit, fixture presence or another mirror of the same upstream data for content freshness.
- Use a separately licensed result source (StrikerAPI/API-Football or an authorized official feed) for live result cross-checks once credentials and actual responses are available.

## 2. ESPN fixture comparison window — code remediation submitted

Root cause: the scoreboard collector requested today plus 14 days (15 dates). The latest comparison had three Open-Matchday fixtures dated 27 December while the ESPN event window ended 26 December. These rows were correctly classified OUTSIDE_ESPN_EVENT_WINDOW, not mismatches.

Remediation in this branch:
- ESPN collector horizon increased to 21 days ahead (22 dates including today).
- Regression expectation updated.
- Draft PR #5: https://github.com/ufukblt/Futbol/pull/5

Acceptance is not yet complete: a fresh live collection must show whether the 27 December event records are now returned. A mocked test proves only the configured horizon.

The 94/96 ESPN figure is event-window observation coverage, not proof that two clubs lack an ESPN alias. A scoreboard feed does not promise that every club will appear in every requested date window. AJ Auxerre and Toulouse FC remain NOT_OBSERVED until a source event actually supplies their source names/IDs; do not invent aliases.

## 3. StrikerAPI live source verification — private workflow prepared

The existing PIT xG collector already uses exact provider game IDs, league-stage matches, strict prior-date cutoffs and only `shot.xg_point_in_time`. It does not substitute current/revalued xG. The collector's per-run cap is now explicitly bounded at 400 credits for a controlled monthly probe.

New manual-only workflow:
- `.github/workflows/phase1-strikerapi-provider-probe.yml`
- Requires `STRIKERAPI_API_KEY` in GitHub Actions Secrets; no key is requested in chat or committed.
- Selects one fresh, provenance-backed upcoming fixture per league.
- Performs exact schedule crosswalk and league-stage history crosswalk; exports sanitized provider final scores with per-query timestamps and response hashes.
- Fetches provider data-status before accepting fields. PIT xG runs only when the provider's plays/events dataset is fresh; odds/movement runs only when the odds dataset is fresh; score comparison is blocked unless games data and both source snapshots pass freshness/provenance gates.
- Collects up to 300 credits of PIT shot xG for three prior home/away matches per target team, using only `xg_point_in_time`.
- Collects odds and pre-kickoff line movement only for exact schedule matches.
- Compares StrikerAPI final scores with Open-Matchday results using exact normalized home/away identity and <=15-minute kickoff tolerance; reports agreements, conflicts, unmatched, ambiguous and kickoff conflicts separately.
- Publishes aggregate coverage counts only; raw provider responses remain on ephemeral runner storage and are deleted.
- Manual only; not scheduled. Do not run more than once per free-credit month without checking the provider balance.

Worst-case planned credit budget for five exact fixtures:
- schedule crosswalk: 2
- five league history queries: 10
- PIT shot-event calls: at most 300
- data-status + five odds + five movement calls: at most 76
- **maximum: 388 credits**, within the documented 500-credit free monthly allowance, leaving 112 credits.

This is a targeted probe, not full-league coverage. A missing secret, provider error, exact-name mismatch, null PIT xG or incomplete history remains explicitly reported. It cannot certify five-league production coverage by itself.

## 4. Provider semantics and rights

StrikerAPI's current documentation states:
- `get_team_stats` is a per-match aggregate and can include league and cup matches; do not label it league-only.
- `xg_point_in_time` is the field for chronological historical backtests; current/revalued `xg` is not a point-in-time field.
- `get_lineups` returns announced team sheets once published, usually about an hour before kickoff.
- `get_availability` is squad-presence evidence, not a medical injury report. Squad absence must not be labelled injury.
- The provider permits internal storage, own-model training/backtesting and derived model products while the account remains open, but prohibits raw/bulk feed redistribution. It does not grant league rights and offers no SLA or record-level revision history.

Open-Matchday remains restricted to informational/non-commercial use with attribution and underlying provider-rights caveats. Its current normalized observations are research-only, not a cleared commercial production feed. PitchAPI remains excluded from betting-oriented production use pending written clarification.

## 5. V26 workbook consistency — independently audited

A read-only audit was run against the Library canonical workbook and the V26 audit workbook.

Evidence: `v64_v26_workbook_parity.json`.
- 303/303 historical fixture keys matched; no duplicates or unmatched rows.
- Home and away lambda values matched exactly for all 303 rows.
- Most likely score matched 303/303.
- Training/control labels matched 303/303 (212 training, 91 control).
- V26 1X2 probabilities matched the documented power transform (p_i^{1/0.91}/\sum_j p_j^{1/0.91}) within the two-decimal percentage rounding tolerance.

This closes canonical-workbook-to-V26-audit-workbook consistency only. It does **not** establish numerical parity between GitHub `offline_model_engine.py` and the V26 workbook model. That separate parity gate remains OPEN.

## 6. Persistent database and prospective validation — external/temporal gates

- SQLite migrations, integrity checks and backup/restore helpers are implemented and tested in temporary CI storage.
- A persistent production database, owner-controlled credentials/access, scheduled backup and an actual restore rehearsal are not present. Do not use the public repository as a raw provider-data store.
- Genuine prospective locks cannot be manufactured retrospectively. The target remains at least 100 real pre-kickoff locks, at least 20 per league, across three chronological windows.
- No lock should be counted until the canonical workbook/model parity path, fresh source evidence, kickoff cutoff and immutable lock hash are verified.
- V26 model parity to the repository engine, per-league walk-forward validation, calibration and release gates remain separate from workbook-to-workbook consistency.

## 7. Phase boundary

PR #3 remains Phase 1 Draft/HOLD. PR #4 remains untouched and Phase 2 is not started. PR #5 is a Phase 1 remediation draft stacked on PR #3. Main, the canonical 529-match workbook, model coefficients and historical predictions remain unchanged.

### Score-reconciliation hardening

- The provider score comparison uses the oldest observation timestamp across all included Open-Matchday score rows and the oldest StrikerAPI query timestamp across all league responses; one fresh response cannot hide an older league response.
- Home and away score observations must carry the same result-file SHA-256, source URLs, and matching observation timestamps. The fixture file hash is recorded separately from the result-file hash.
- A zero-overlap comparison is `NO_COMPARABLE_MATCHES`, never `VERIFIED_NO_SCORE_CONFLICTS`.
- Provider `games` freshness and the Open-Matchday 72-hour source window are mandatory before any score count is accepted.

## 8. Regression verification update

- Latest full GitHub Actions run for commit `a29e4f615841d4be7aa8d67a7307ea0c61fd8e8c` completed successfully: **207 tests passed, 1 skipped, 0 failures**. The suite includes upstream Open-Matchday build metadata parsing, stale-content target rejection, provider-relative latest-result lag detection, score-reconciliation content freshness gates, V26 workbook parity, provider dataset-status capture and provider history crosswalk.
- A separate mocked source-collector/audit workflow also completed successfully on the same commit (31 tests).
- Provider freshness classification fails closed when `plays` and `events` disagree; the GitHub Actions output writer is tested for real newline delimiters.
- Earlier non-failing CSV `ResourceWarning`s were corrected with context managers; the latest full run produced no resource warnings.
- The single skipped test requires a normalized canonical-ID snapshot that is not currently available in the repository. It is not counted as a pass or as data coverage.

## 9. Manual free-source live probe

Added `.github/workflows/phase1-free-live-source-probe.yml`. It can be launched manually from GitHub Actions without a provider secret. It collects the latest Open-Matchday build summary and CSV snapshots, the expanded 21-day ESPN scoreboard window, fixture reconciliation, normalized coverage and the source-quality report. It publishes only a sanitized summary in the Actions run and removes local snapshots afterward. It does not commit data, upload raw payloads, create predictions or modify model history.

This workflow is prepared but has **not yet been run**. Its live output is still required to close the ESPN horizon and current upstream coverage gates.

## 10. Per-league upstream result freshness

- The collector now captures the upstream `build_summary.json` generation timestamp, SHA-256, and each league's `latest` completed-result date separately from the local retrieval timestamp.
- Normalized completed-match observations retain the per-league latest result date and upstream build provenance.
- Score reconciliation requires the latest actual result date for both home/away observations to be no older than the configured 72-hour window. A recently generated summary cannot make an old league result feed appear fresh.
- Regression coverage includes a fresh build summary with a stale latest-result date; the comparison is blocked rather than counted as agreement or conflict. It also compares the primary latest-result date against the provider's latest completed match date per league, so an upstream feed that lags the provider is blocked even when its build timestamp is recent.
- The currently observed Open-Matchday summary was generated on 12 December 2026, but the five major leagues' latest-result dates differ (for example, Premier League 6 December versus several others 11 December). Summary freshness is not equivalent to all-league result freshness; this source remains informational/non-commercial and must pass per-league gates before any comparison.


## Latest remediation checkpoint — 2026-12-13 10:16 UTC

- Review found that ESPN collection had a 21-day horizon while fixture reconciliation still filtered Open-Matchday fixtures to 14 days. Reconciliation is now aligned to an inclusive 21-day horizon, with a regression test proving day 21 is included and day 22 excluded.
- The same regression run exposed a missing independent freshness gate for the per-league `latest` result date. Added `primary_latest_result_date_fresh`; date-only upstream metadata is treated conservatively, requiring the date to fall within the safe calendar-day window for the configured 72-hour policy. This is separate from the check that the primary feed is not behind the provider.
- Latest verified PR head: `367d2f449216ebcf5e960d48520466a30b634c0e`.
- Python regression workflow [49097237854](https://github.com/ufukblt/Futbol/actions/runs/49097237854): **207 tests passed, 1 skipped, 0 failures**.
- Source collector workflow [49097237865](https://github.com/ufukblt/Futbol/actions/runs/49097237865): completed successfully.
- The prior failing regression run at `97bd65d` is superseded by the passing head above; its failure identified the missing date-only freshness gate and was not hidden.
- The manual free-source live probe remains unrun; this environment has no GitHub Actions workflow-dispatch action. The workflow itself is present, but live coverage cannot be claimed until it is manually launched in GitHub Actions.
- PR #5 remains Draft/HOLD. No merge, deployment, Phase 2, canonical workbook edit, forecast change or model-coefficient change.

## 11. Current main-branch live baseline

The scheduled main-branch snapshot commit `105742a305bd58984a46efaa5e7e4cf08ee0c7e7` (2026-12-13 06:56 UTC) recorded 15/15 Open-Matchday CSV files fetched and 75/75 ESPN scoreboard requests fetched, with 72 ESPN events across the five leagues. The reconciliation output contained 72 rows labelled `MATCHED`, but its own method note says these are name/date candidates for review before model use. It is legacy candidate evidence, not the strict freshness-aware v2 accepted by this remediation branch.

Main's current ESPN snapshot is still a 15-date window (today + 14). The new no-secret branch workflow is prepared to measure the 22-date window (today + 21) and publish strict reconciliation/coverage counts. That live branch workflow has not yet been launched. The scheduled main snapshot commit touched source/normalized data only, not the canonical workbook or model coefficients.


## V26 numerical parity audit — 2026-12-13

- Read-only inspection of the V26 workbook, canonical 529-match workbook and GitHub `offline_model_engine.py` found that they are different model families. V26 describes a league/team ridge-regularized log-linear Poisson model with team attack/defense coefficients and T=0.91 probability calibration; GitHub offline engine is last-five Form and xG means with league-baseline scaling, plus an arithmetic Harman50 and independent Poisson distribution.
- The existing 303/303 parity result is canonical-workbook-to-V26-workbook stored-row consistency only. It is not GitHub engine parity. No honest numerical parity test can be claimed until a V26-equivalent estimator is reconstructed using strictly prior match-level rows at each historical cutoff.
- Added `V64_V26_ENGINE_PARITY_GAP.md` with model-spec comparison, evidence boundaries and safe next steps. No model implementation, coefficient, workbook or historical prediction changed.
- V26 numerical engine parity remains OPEN. V26 workbook records 0 accepted prospective live locks; historical replay rows remain historical only.

- Additional read-only diagnostic: reapplying V26's currently stored league/team coefficients to all 303 historical forecast rows reproduced neither home nor away lambdas exactly (home lambda MAE 0.1760; away MAE 0.1434; 0/303 exact for either). The stored coefficient table is not a per-fixture historical coefficient archive, so a chronological refit or historical coefficient snapshots are required. Details in `V64_V26_ENGINE_PARITY_GAP.md`.


## SQLite restore integrity hardening — 2026-12-13

- Added an optional expected SHA-256 check to `restore_database`. It validates the exact backup bytes before SQLite integrity checking and restoration; malformed or mismatched hashes fail closed.
- Added regression tests for correct-digest round-trip, valid-database digest mismatch and malformed digest. This is a code/test improvement only; no persistent database or backup was created.
- Operational backup schedule, protected off-site digest/manifest storage and a real restore rehearsal remain OPEN.

- Added `V64_DATABASE_OPERATIONS_RUNBOOK.md` covering private deployment boundaries, protected backup manifests, SQLite online backup, expected-digest restore, integrity/FK/migration/row-count checks, scheduling and the still-open production acceptance gate. It is an operating procedure, not a claim that a persistent database or restore rehearsal exists.


## Deep five-league source research — 2026-12-13

- Added `V64_DEEP_SOURCE_RESEARCH_2026-12-13.md` with a field-by-field source inventory for fixtures/results, xG, lineups, injuries/suspensions, odds, corners/cards/shots and referees; provider pricing/credits; current official terms; source-level license constraints; point-in-time semantics; and a controlled live-probe acceptance protocol.
- Updated `V64_DATA_SOURCE_AND_LICENSE_AUDIT.md` to supersede earlier terms summaries. Key corrections: PitchAPI terms current as of 11 Dec 2026 but betting-integration licensing remains explicitly unresolved; OpenFootAPI Developer is a $14/month top-five xG/lineup challenger with upstream license obligations; API-Football terms do not grant league rights and betting use may need additional permission; OddsRelay business use requires Enterprise.
- Direct StrikerAPI endpoint docs confirm `list_games` 2 credits with league/knockout stage filter, `get_events` 10 credits with shot `xg_point_in_time` plus cards/corners, `get_lineups` 5, `get_availability` 5 and `get_team_stats` 5. The latter includes league and cup stages together and is not accepted as league-only xG history.
- Budget finding: a complete five-league sample of one target fixture per league with five previous games for each side requires up to 50 event calls (500 credits) plus five league schedule queries (10 credits), exceeding the 500-credit monthly free allowance before odds or lineup calls. Four-match history fits the budget but fails the current five-match xG completeness gate.
- StrikerAPI `xg_point_in_time` is not a substitute for our own record capture timestamp; provider documentation says no record-level revision history. Historical values downloaded after a cutoff cannot be retroactively treated as immutable pre-kickoff evidence.
- No live API credentials or provider payloads were used. Research report is documentation/rights analysis only; no source is promoted, no model changed, and Phase 2 remains closed.
- Linked the deep-source research report from the focused xG, odds, and lineup/injury audit files so their older summaries cannot be read without the superseding 13 Dec findings. These are documentation-only changes; no source payload or model input was added.
- StrikerAPI Data Atlas coverage ledger was checked separately from freshness: fixtures/results are marked Available, but lineup/box scores, events, shot xG and odds are Partial. Five-league xG is broadly covered from 2013/14 with match/season exceptions; daily odds have one or two books per match since 2024/25, with deeper historical archive coverage. The provider's own atlas says coverage is not a freshness signal; V64 must retain data-status and per-fixture completeness gates. Added this to the deep-source report §9.


## V26 model engine reconstruction — 2026-12-13

- Located the original archived V26 implementation in Library notebook `Futbol_Modeli_Tek_Model_Guncelleme_Motoru.ipynb`; it specifies the exact ridge objective, clipped linear predictors, zero-sum stabilizer, L-BFGS-B fit and T=0.91 1X2 calibration. The prior static-coefficient-only parity gap is superseded.
- Added separate research implementation `v26_team_strength_engine.py` and tests `test_v26_team_strength_engine.py`. It preserves Form/xG/Harman50, excludes same-day/future rows, excludes missing/NaN xG rather than imputing, and supports V26 target-venue and V27 both-venues history gates.
- V26 303-row archive chronological replay: 303/303 fixture joins and target-venue eligibility; home lambda MAE 0.00005376, away lambda MAE 0.00004589; 1X2 probability MAEs 0.00002632 / 0.00002576 / 0.00002738; most-likely score agrees 303/303.
- V27 120-match strict-date reference: 102 eligible / 18 excluded. Independent replay on 102 eligible rows: home/away lambda MAE 0.00003369 / 0.00002436; score NLL MAE 0.00002703; 1X2 log-loss/Brier MAE 0.00003910 / 0.00002612; most-likely score agrees 102/102.
- V27 comparison uses raw 1X2 (T=1.0); V26 archive uses T=0.91. These settings were kept separate. Both references are historical replays, not prospective immutable locks.
- Added NumPy/SciPy as explicit dependencies and included the V26 engine tests in CI. Latest verified V64 head `d137c459bdfb39db86cdee8f27d2d3ed7e6e1b1e`: 216 Python tests passed, 1 skipped ([run 49099770313](https://github.com/ufukblt/Futbol/actions/runs/49099770313)); 31 source collector tests passed ([run 49099770323](https://github.com/ufukblt/Futbol/actions/runs/49099770323)).
- V26 candidate remains research-only; no production promotion, no merge, no Phase 2. Prospective locks remain 0 accepted.

## Live public-source baseline audit — 2026-12-13

- Inspected the real scheduled main-branch run [49079193912](https://github.com/ufukblt/Futbol/actions/runs/49079193912), its persisted manifests, reconciliation and normalized source-quality report. Added `V64_LIVE_PUBLIC_SOURCE_BASELINE_2026-12-13.md`.
- Open-Matchday fetched 15/15 files; ESPN fetched 75/75 scoreboard requests and returned 72 events; the older main-branch candidate reconciliation marked 72/72 as matched. This is not the stricter later V64 branch reconciliation method.
- Normalized snapshot: 1,752 fixtures, 11,090 observations, zero orphan observations and zero invalid/missing observation timestamps.
- Result freshness: Premier League latest result 6 Dec (stale against 72h gate); La Liga, Bundesliga, Serie A and Ligue 1 latest result 11 Dec (fresh at evidence time).
- Completed-match home/away goals populated 100% in all leagues. Shots, shots on target, corners and cards populated 100% Premier League and 98.69–99.29% in the other four leagues. These are completed-match CSV fields, not xG or future-fixture coverage.
- Actual observed PitchAPI xG/xGA, shot metrics, big chances and lineup groups are 0/fixture; StrikerAPI lineup/availability/odds/movement are 0/fixture; manual injury/probable-XI observations are 0/fixture. These remain UNKNOWN/NULL.
- The evidence run checked out main commit `b2a1b817...`; it is not validation of later V64 branch fixes. The feature branch manual live-source workflow remains undispatched because no workflow-dispatch action is available in this execution. No provider secret was used.

## Independent V26 replay verification and archive restore rehearsal — 2026-12-13

- Independently reopened the canonical 529-row Library workbook read-only and reproduced the V26 objective from the archived notebook: home/away intercepts; shared team attack/defence; eta clipped to [-4,2.5]; Poisson xG loss; ridge=2; zero-sum penalty=100; L-BFGS-B maxiter=3000; strict prior-calendar-date filtering.
- On all 303 V26 archived forecasts: 303/303 eligible, home lambda MAE 0.0000537643, away lambda MAE 0.0000458865, max errors 0.00067227 / 0.00037520, top score agreement 303/303. After T=0.91, archived `Gecmis_Tahminler` probability MAE was 0.00002632 / 0.00002576 / 0.00002738 for home/draw/away. This independently confirms the chronological replay; the static final-coefficient mismatch remains a warning against using current coefficients for old fixtures.
- On V27's 102 eligible strict-both-venues rows, independent replay lambda MAE was 0.0000336881 home and 0.0000243571 away; max errors 0.00021981 / 0.00010483; most-likely score agreement 102/102. These are retrospective replays, not immutable live locks.
- Added `V64_DISPOSABLE_ARCHIVE_RESTORE_REHEARSAL_2026-12-13.md`. A disposable SQLite mirror of the canonical 529 match/xG rows was backed up with the online backup API and restored to a new path using expected SHA-256 validation. Counts (5 leagues, 120 teams, 529 matches, 529 xG rows) and xG sums matched exactly; integrity and foreign keys clean; wrong digest rejected before destination creation.
- Restore rehearsal scope is deliberately limited: disposable mirror schema, not full V64 migration schema or persistent production DB. Scheduled encrypted backups, private deployment, off-site retention and production restore drill remain OPEN.
- Same-sample comparison on the 303 fixtures common to V26 and the canonical Form/xG/Harman50 walk-forward: V26 T=.91 exact score 12.21%, top-3 30.03%, score NLL 3.0191, 1X2 logloss 0.9702, Brier 0.5768, accuracy 52.81%, within-one-goal 65.35%. Form: 8.58%, 24.09%, 3.4269, 1.1777, 0.6837, 47.52%, 52.48%; xG: 7.92%, 27.39%, 3.1519, 1.0707, 0.6448, 45.87%, 57.76%; Harman50: 8.58%, 29.04%, 3.1929, 1.0835, 0.6476, 49.17%, 57.10%. The baseline engine's archived 1X2 probabilities were reproduced on these rows with mean absolute errors below 0.0000017.
- V26 control subset (91 fixtures) remains exploratory but is stronger in this replay: V26 T=.91 1X2 LL 0.8950 / Brier 0.5226 / accuracy 62.64%; Harman50 1.0171 / 0.6050 / 51.65%. Paired date-cluster bootstrap over 8 dates favors V26 on LL/Brier vs Form, xG and Harman50; score NLL vs Harman50 CI narrowly crosses zero. This is historical evidence, not prospective proof or promotion.
- V26's 303-row archive was also split into three chronological windows (11 unique dates/window): exact score 14.12%, 10.58%, 12.28%; 1X2 LL 1.0242, 0.9866, 0.9150; Brier 0.6180, 0.5869, 0.5370. Full details are in `V64_V26_ENGINE_PARITY_GAP.md` §8.

## Three-window matched model comparison — 2026-12-13

- Added `V64_V26_FORM_XG_HARMAN_3_WINDOW_COMPARISON_2026-12-13.md`. Reopened the canonical 529-match workbook, V26 303-row archive and the existing Form/xG/Harman50 offline backtest. Exact common intersection: 301 fixtures; two V26 fixtures had no Form/Harman forecast and were excluded rather than imputed.
- Overall raw-probability common-sample results: V26 TeamStrength LL 0.97089 / Brier 0.57709 / exact 12.29%; Form 1.10560 / 0.64397 / 7.97%; recent xG 1.00268 / 0.59848 / 11.63%; Harman50 1.01252 / 0.60317 / 10.63%. Harman50 had the best overall 1X2 accuracy (54.15%) vs V26 53.16%.
- Three non-overlapping chronological windows (42, 179, 80 common fixtures): V26 led log loss and Brier in all three, but did not lead 1X2 accuracy in W1/W2. Small/uneven window sizes mean descriptive stability only.
- V26 original 91-row control: raw LL/Brier 0.90499/0.52958; archived T=0.91 0.89505/0.52257; 1X2 accuracy 62.64%, exact score 13.19%.
- Secondary train-only temperature calibration fitted on the same 210 common training fixtures: Form T=2.00 (grid boundary, unstable), xG T=1.32, Harman50 T=1.49, V26 T=0.89. On 91 control rows, V26 LL/Brier 0.89279/0.52099; paired 20k bootstrap differences vs Form/xG/Harman50 remained below zero for both LL and Brier. This is still a small retrospective holdout, not prospective proof.
- Methodology remains separate: no Form/xG/Harman/V26 blending; no model promotion; accepted genuine prospective immutable locks remain zero.

## Prospective lock readiness check — 2026-12-13 10:56 UTC

- Added `V64_PROSPECTIVE_LOCK_READINESS_2026-12-13.md` using the real main-branch source snapshot captured 06:56 UTC, evaluated against current 10:56 UTC local time.
- 72 earlier matched future events reduced to 69 still pre-kickoff within the 14-day horizon. 29 pass V63 minimum 10 prior matches/team and 14-day latest-history gate; per-league: PL 7, La Liga 6, Bundesliga 4, Serie A 9, Ligue 1 3.
- Premier League is excluded because its latest result row remains 6 Dec and Dec 12 fixtures are still marked scheduled/unknown; this source does not contain intervening PL results. The remaining 22 Form-only research candidates are La Liga 6, Bundesliga 4, Serie A 9 and Ligue 1 3.
- Current normalized snapshot contains zero xG/xGA, lineup/injury, odds/movement and referee evidence. XGMind 4 Dec snapshot is older than the 12-hour V63 freshness gate. Harman50 remains NULL when xG is unavailable.
- These are readiness candidates, not locks. No lock was created. The 100-lock gate remains unmet (0 accepted genuine locks). Main snapshot is baseline evidence; feature-branch 21-day live workflow remains undispatched.

## Critical lock-readiness correction and pipeline repair — 2026-12-13

- Rechecked all normalized fixtures, not just latest-result dates. Found 21 overdue 12 Dec fixtures still marked `SCHEDULED_OR_UNKNOWN` across all five leagues: PL 4, La Liga 4, Bundesliga 5, Serie A 3, Ligue 1 5. This supersedes the earlier preliminary count of 22 Form-only candidates; **all five leagues are currently ineligible and candidate count is zero**.
- `create_prospective_locks.py` previously read only the 529-match workbook for model history and had no explicit per-league overdue-result completeness gate. It now requires normalized fixtures/observations and uses provenance-verified Open-Matchday completed results for the Form arm.
- Added exact normalized file-to-manifest SHA-256 and capture-time matching; complete same-snapshot home/away scores only; strict kickoff/capture cutoff; explicit Open-Matchday alias mapping; 72-hour latest-result freshness; and a 6-hour grace/72-hour lookback gate for overdue unresolved or completed-without-score fixtures.
- Current result feed has no PIT xG. xG and Harman50 remain NULL; stale workbook xG is not borrowed. Form-only locks can be considered only after the league result-completeness gate passes.
- Updated daily snapshot workflow to pass normalized history into the lock runner and documented private/local lock execution in `FORECAST_LOCKING.md`. The public runner still lacks the private canonical workbook, so no locks were created.
- Added tests for normalized score provenance, missing score pairs, late capture, alias failures, overdue fixtures, completed-without-score fixtures, stale latest results, manifest hash mismatch and normalized-history lock flow.
- No genuine lock created; 100-lock gate remains 0/100. The prior 22-candidate count is formally superseded.
- CI on exact PR head `43953dabcfd3675b693ac60d0461e06f14afdb44`: Python regression **219 passed, 1 skipped** ([run 49101592599](https://github.com/ufukblt/Futbol/actions/runs/49101592599)); source collector **31 passed** ([run 49101592604](https://github.com/ufukblt/Futbol/actions/runs/49101592604)). Both succeeded. The manual live-source workflow remains undispatched; no live provider payload or immutable lock was fabricated.

## 11. PIT xG five-match eligibility hardening — 2026-12-13

- A code audit found that the manual provider probe requests three prior home/away venue matches per target team (up to 300 event credits). The collector previously emitted those three-match aggregates as `model_inputs.json`, and the generic provider loader accepted three because its broad minimum-history setting is three. That conflicted with the provider xG feature's declared last-five window and the five-match completeness requirement.
- Added an independent `MIN_PROVIDER_XG_GAMES=5` gate in both the PIT xG collector and provider model-input loader. Three- and four-match samples remain diagnostic observations only; they produce no model-ready team-strength rows and cannot enter the provider xG path. Missing history is not imputed.
- The 300-credit/three-match private probe remains deliberately a source-quality diagnostic. It does **not** meet the five-match model-input gate. A full five-match history for one target per five leagues can require 500 event credits plus 10 league-history credits before odds, status, lineups or availability; it cannot fit the 500-credit free monthly allowance.
- Added regression tests for a complete five-match input and for a three-match diagnostic sample being rejected by the model loader. CI is running on the new branch head; results will be recorded only after completion.
- No provider key or live provider call was used. No predictions, canonical workbook, model coefficients or main-branch files were changed. Phase 1 remains HOLD; no Phase 2 or merge.

## 12. PIT xG eligibility regression verification — 2026-12-13

- Python regression suite on the code-change commit: **220 tests passed, 1 skipped, 0 failures** (run [49101665077](https://github.com/ufukblt/Futbol/actions/runs/49101665077)). The skipped normalized canonical-ID snapshot test remains a data-availability limitation, not a pass.
- Source collector suite: **31 tests passed, 0 failures** (run [49101664971](https://github.com/ufukblt/Futbol/actions/runs/49101664971)).
- New tests prove five complete venue matches are accepted and a three-match sample yields zero model-ready rows and is rejected by the provider model loader.
- The two successful CI runs cover code commit `c38b03580379f2c9b180be727b940ec1d6da4196`. Subsequent commits only append documentation; no source or model code changed after the tested commit.
- PR #5 remains open and draft; no merge, Phase 2, production deployment, provider credential use or live private API request occurred.


## Upstream content provenance and private xG probe readiness — 2026-12-13

- Directly inspected Open-Matchday `build_summary.json` (generated 2026-12-12 14:19:45 UTC) and all five `results_2627.csv` files. Latest result dates are PL 6 Dec; La Liga, Bundesliga, Serie A and Ligue 1 11 Dec. The CSVs contain no 12 Dec result rows although fixture CSVs contain 12 Dec fixtures. This independently confirms the 21 overdue unresolved fixtures are an upstream content gap, not a local adapter issue.
- The feature-branch collector captures upstream build-summary timestamp, SHA-256, freshness and per-league latest-result dates. The lock runner now verifies upstream build freshness/hash and requires each normalized league latest-result date to match the upstream manifest, in addition to normalized file hash/capture-time validation and overdue fixture checks.
- Added `audit_result_completeness.py`; scheduled snapshots and the manual public-source probe emit a sanitized per-league result completeness report, including upstream content build status and latest-result date parity.
- PitchAPI private probe upgraded: collector records exact match/team identity metadata; `pitchapi_coverage_report.py` calculates shot-level xG completeness, lineups (confirmed vs predicted), stats/events coverage and number of teams with five complete xG matches. The private workflow emits aggregate counts only and deletes raw payloads. It is not live-run because `PITCHAPI_API_KEY` is not configured; the output remains research-only pending intended-use rights clarification.
- The StrikerAPI provider workflow remains a three-match-per-team diagnostic sample, not a V63 five-match xG eligible sample. It is also not live-run; no provider keys or payloads were used.
- Latest validation at code head `12be64cd25495f1790e947c34a8a20bce3a12da7`: Python regression **237 passed, 1 skipped** ([49103340512](https://github.com/ufukblt/Futbol/actions/runs/49103340512)); source collector **31 passed** ([49103340509](https://github.com/ufukblt/Futbol/actions/runs/49103340509)); Offline Model QA **66 passed** ([49102942254](https://github.com/ufukblt/Futbol/actions/runs/49102942254)).
- Current decision unchanged: all five leagues ineligible for locks due upstream result incompleteness; 0 genuine prospective locks; xG/Harman50 remain null; PR #5 remains Draft/HOLD and unmerged.

## 13. OpenFootAPI alternative source probe — 2026-12-13

Official documentation and terms were rechecked before implementation:

- The Free Starter tier is limited to 5,000 requests/month and covers fixtures, results, competitions, standings and search. It does **not** include top-five-league xG shot maps, confirmed lineups or live event endpoints.
- The Developer tier is listed at USD 14/month and includes top-five-league xG/shot maps, lineups and live events, with 250,000 requests/month. Coverage remains best-effort and varies by match; a plan entitlement is not evidence that a given fixture has data.
- The five target competition identifiers listed by the provider are `comp_premier_league_eng`, `comp_laliga_es`, `comp_bundesliga_de`, `comp_serie_a_it`, and `comp_ligue_1_fr`.
- The API response contract documents generation time, access tier and source metadata inside `meta` (the public docs do not specify a fixed timestamp field name); the acceptance probe checks common timestamp-key variants, records the returned source/license metadata and response SHA-256. A missing/naive source timestamp or missing source/license metadata is not treated as verified provenance.
- The provider's Terms of Service (effective 7 Sep 2026) permit internal statistical research, model training, evaluation and retention of lawfully received data. However, every underlying source licence remains independently binding; attribution/share-alike and redistribution restrictions cannot be waived by OpenFootAPI. The service has no guaranteed SLA.
- The xG endpoint returns only upstream-published shot rows and has no per-match completeness field. Missing shot maps may return `404 feature_not_available`; a successful fixture or lineup response does not imply xG availability. The probe therefore counts only complete shot rows and never fills missing xG with zero.
- Added `openfootapi_acceptance_probe.py`: read-only five-league catalog and fixture scan plus a configurable sample of completed matches for xG, lineup and event endpoint checks. It emits only sanitized counts, metadata, timestamps and response hashes; raw provider payloads and provider match IDs are not persisted in the report.
- Added `.github/workflows/phase1-openfootapi-acceptance-probe.yml`, manually dispatched and requiring `OPENFOOTAPI_API_KEY` as a GitHub Actions Secret. The default sample is three completed matches per league (maximum 51 requests including catalog and fixture calls). It creates no model inputs and does not change the canonical workbook.
- Added `test_openfootapi_acceptance_probe.py` and included it in the Phase 1 Python regression workflow. Five local unit tests passed for metadata extraction, timezone-aware source timestamps, missing shot-xG handling, confirmed-vs-predicted lineups, five-league coverage and sanitized match IDs.
- Live provider verification remains OPEN: this environment has no configured OpenFootAPI key and could not reach the API host directly. No paid plan was purchased and no API payload is claimed as tested. The manual workflow is prepared for an authorized key; a free Starter key can verify catalog/fixtures, while xG/lineup endpoints require the Developer tier.
- This is a Phase 1 source acceptance tool only. It does not promote OpenFootAPI, authorize Phase 2, create forecasts or alter Form/xG/Harman50/V26.


## 14. OpenFootAPI source timestamp separation and CI verification — 2026-12-13

- Hardened the acceptance probe to distinguish API response generation time from upstream source-record update/publication timestamps. The API docs describe response generation time and `meta.sources`, but do not specify a single fixed timestamp key; the probe checks common source timestamp variants and records them separately.
- A response-level generated timestamp alone is not treated as proof that the underlying match record or shot map was freshly updated. Missing upstream source-record timestamps remain an explicit provenance gap.
- Added a regression case proving an upstream `updatedAt` is retained separately from `generatedAt`; naive timestamps remain rejected.
- Latest PR #5 head: `e73f3b7721426f1ab6af2fa4347c10396f573f5b`.
- Python regression CI [run 49103844422](https://github.com/ufukblt/Futbol/actions/runs/49103844422): **244 tests passed, 1 skipped, 0 failures**.
- Source collector CI [run 49103844418](https://github.com/ufukblt/Futbol/actions/runs/49103844418): **32 tests passed, 0 failures**.
- The OpenFootAPI manual live workflow remains undispatched because no API key is configured. No private live response is claimed; no paid plan, merge, model promotion, prospective lock or Phase 2 activity occurred.


## 15. Football Charts — second independent five-league xG and match-statistics candidate — 2026-12-13

Official API, xG coverage, quality and terms pages were inspected. This is a separate provider from OpenFootAPI and StrikerAPI.

- Five target league codes are explicit: Premier League `premier`, La Liga `spain1`, Bundesliga `germany1`, Serie A `italy1`, Ligue 1 `france1`.
- Free key: 200 requests/day after email confirmation (100/day before confirmation); current and previous season fixtures, results, standings and model probabilities. No per-match xG or match-statistics payload on the free tier.
- Personal plan: EUR 19/month or EUR 49 one-off All-Seasons Pass active through July 2027; 5,000 requests/day, personal/research use, historical seasons from 2015 (2019/20 excluded), per-match team xG and match statistics where held.
- Provider-reported xG coverage as of 29 Nov 2026: Premier League 1,634 matches since 2022/23; Ligue 1 1,402; Bundesliga 1,320; Serie A 1,643; La Liga 1,654 — 7,653 reported matches across the five target leagues. These are provider coverage claims, not yet independently fetched and validated by V64.
- The match statistics include team xG, shots, shots on target, corners, cards, possession and other fields where held. Missing `stats` or missing xG is null/absent, never zero. The source uses its upstream providers' xG models; it does not compute its own shot-level xG. No player xG, shot-by-shot coordinates, lineups or in-play event feed are supplied by this product.
- API closing odds are market-average prices, not bookmaker-specific lines. The separate historical odds archive contains bookmaker opening/closing prices for 2020/21–2025/26; published coverage is 26 of 29 bookmakers, and the full 98-league archive is EUR 199 (single league EUR 29). No purchase was made.
- Terms of sale (updated 9 Nov 2026): free key and Personal plan allow personal analysis, research, learning and private projects; attribution `Data by football-charts.com` is required; raw API responses or substantial extracts may not be redistributed. Commercial plan is required for anything other people use (app/site/bot/channel). This V64 project remains a private research workflow.
- API documentation says the dataset refreshes daily around 06:00 UTC. The finished-match schema documents `kickoff_utc`, `source_url` and attribution but no per-match update timestamp. The probe therefore stores our capture timestamp and response SHA-256, records any optional record timestamp if returned, and leaves strict record-level freshness UNKNOWN when absent. A daily refresh claim alone does not pass the V64 strict freshness gate.
- The provider's own result-quality page reports 4,447/4,448 score agreements (99.98%) against API-Football, generated 6 Sep 2026; this is a useful published cross-check but is not a substitute for V64's own current five-league comparison.
- Added `footballcharts_acceptance_probe.py`: 11 read-only requests per run (catalog + results and fixtures for each league), summarizes xG completeness and the number of teams with at least five complete xG matches, plus shots/corners/cards coverage. It deliberately excludes the provider's own model probabilities and never writes raw payloads or model inputs.
- Added `.github/workflows/phase1-footballcharts-provider-probe.yml`, manually dispatched and gated by the `FOOTBALL_CHARTS_API_KEY` GitHub Secret. A free key can verify fixtures/results; a Personal key is required to test paid xG/stat fields. No paid plan was purchased.
- Added three unit tests for five-league mapping, five-match team xG coverage, missing xG handling and timezone-aware kickoff validation. Live API payload verification remains OPEN until the manual workflow runs with an authorized key.
- This source is an xG/match-statistics challenger and possible future feed, not promoted to model input. No source was averaged with other providers; no model, archive, or Phase boundary changed.


## 16. Football Charts probe regression CI — 2026-12-13

- Exact tested head: `69dd005169d31db0f354d68b5d2b9f1c17be2bdf`.
- Python regression [run 49104216881](https://github.com/ufukblt/Futbol/actions/runs/49104216881): **247 passed, 1 skipped, 0 failures**. This includes the three new Football Charts acceptance-probe tests and five OpenFootAPI probe tests.
- Source collector [run 49104216885](https://github.com/ufukblt/Futbol/actions/runs/49104216885): **32 passed, 0 failures**.
- Both workflows succeeded. The manual Football Charts and OpenFootAPI live-provider workflows remain unrun because their respective secrets are not configured. These passing tests validate probe logic only, not live provider coverage or licensing of upstream match feeds.


## 17. Alternative-source legal filter — 2026-12-13

- **Understat direct scraping: excluded.** It has five-league team/player xG and shot-level data, but no official public API and no open licence was identified. Public visibility is not a reuse licence.
- **API.SH Understat proxy: not promoted.** It offers 1,000 free monthly calls and structured Understat data, but its own terms say it retrieves public third-party websites, grants no rights in third-party copyrighted content, and warns that systematic copying of a substantial website database may be restricted. The proxy subscription does not cure Understat's underlying rights.
- **FotMob unofficial API/scraping: excluded.** FotMob explicitly asked the soccerdata project in January 2026 to remove automated scraping/programmatic API access without prior approval. No integration is prepared.
- **Football Charts: preferred candidate for team-level xG/statistics research** because it explicitly licenses its Personal tier for personal/research use with attribution and provides a published five-league xG coverage table. Its lack of match-level update timestamps and lack of lineup/player/event data remain acceptance gaps.
- **OpenFootAPI: complementary candidate** for fixtures, lineups and live events; its upstream competition licences must be checked per response and match-level feature availability is best-effort.
- **StrikerAPI: complementary private-source candidate** for PIT shot xG, lineups/availability and odds, subject to quota and secret availability. Its five-match venue history can exceed the free 500-credit monthly allowance for five-league coverage.
- These are source-role decisions only. No source has been promoted into the model; all model inputs remain blocked until actual payload, timestamps, rights and cross-source validation pass.


## 18. Football Charts no-key live-probe path — 2026-12-13

- The official API docs allow 25 requests/day per IP without a key. The acceptance script now supports this public tier: it omits the Authorization header when no secret is configured and labels the report `no_key_public_25_per_day`.
- One run consumes at most 11 calls (catalog + results and fixtures for each of five leagues), below the documented daily no-key allowance. A free key is optional and raises the allowance to 200/day after email confirmation; xG/statistics remain paid-plan fields.
- The manual workflow no longer requires a secret to perform a fixture/results coverage probe. If a free or Personal key is added later as `FOOTBALL_CHARTS_API_KEY`, the same script automatically uses it and reports the access mode.
- Added a regression test proving that no Authorization header is sent in no-key mode. This remains a public read-only probe; no raw payloads or model inputs are stored.


## 19. No-key Football Charts acceptance probe CI — 2026-12-13

- Exact tested head: `9b1db8245165bfdfbf3b12aeaccfb36070fa7a26`.
- Python regression [run 49104551006](https://github.com/ufukblt/Futbol/actions/runs/49104551006): **248 passed, 1 skipped, 0 failures**.
- Source collector [run 49104551025](https://github.com/ufukblt/Futbol/actions/runs/49104551025): **32 passed, 0 failures**.
- Both CI workflows succeeded. The Football Charts live workflow is prepared to run without a secret using the provider's public no-key quota; no paid subscription or key is required for the fixture/results check. Its xG/statistics fields remain paywalled and unverified.


## 20. OpenFootAPI workflow hardening and final CI checkpoint — 2026-12-13

- Added explicit `access_mode=authenticated_api_key` to the sanitized OpenFootAPI probe report.
- Hardened the parallel manual OpenFootAPI workflow: it now checks out the Phase 1 branch explicitly, writes actual newline-separated GitHub step-summary output, and deletes its temporary sanitized report after publishing.
- Exact latest tested head: `bdc7778a9608cac98adaf72c919d7522933fca53`.
- Python regression [run 49104851208](https://github.com/ufukblt/Futbol/actions/runs/49104851208): **248 passed, 1 skipped, 0 failures**.
- Source collector [run 49104851194](https://github.com/ufukblt/Futbol/actions/runs/49104851194): **32 passed, 0 failures**.
- Both CI workflows succeeded. Neither provider's manual live probe has been dispatched. Phase 1 remains PARTIAL / HOLD; no provider promotion, merge, deployment or Phase 2.


## 15. Football Charts and OpenFootAPI acceptance workflow hardening — 2026-12-13

### Football Charts
- Confirmed official league codes and plan boundaries from the provider's developer, match-statistics and CSV documentation.
- Free public REST tier is suitable for five-league fixture/result/table cross-checks only. It does not provide match xG/statistics, lineups, player data, live scores or bookmaker odds. Paid Personal adds team-level xG, shots, corners, cards and market-average closing odds where held; this is not a bookmaker-by-bookmaker opening/closing feed.
- The provider documents 25 no-key REST requests/day per IP and 200/day with a confirmed free key. The existing manual workflow uses 11 calls maximum per run, records attribution/source URL/fetched timestamp and does not upload raw payloads.
- A redundant duplicate public workflow was removed; the canonical manual workflow is `.github/workflows/phase1-footballcharts-provider-probe.yml`.
- No live provider response has yet been accepted. The provider's daily refresh statement does not replace per-record point-in-time evidence.

### OpenFootAPI
- Added `openfootapi_acceptance_probe.py`, unit tests and manual workflow `.github/workflows/phase1-openfootapi-acceptance-probe.yml`.
- Corrected authentication to use the provider's documented public demo key when no private secret is configured. A user-provided `OPENFOOTAPI_API_KEY` overrides it. The demo key is Starter-equivalent; Developer-only xG/lineups/events endpoints are expected to return explicit plan restrictions.
- Pacing is 2.1 seconds per request to respect the published 30 requests/minute demo-key limit. At three finished matches per league, one probe uses at most 51 requests over more than one minute.
- Per-match output retains only a SHA-256 match-ID token, kickoff and sanitized endpoint status/source/licence/timestamp metadata. Raw provider responses are neither persisted nor uploaded.
- Updated the deep source research report with Football Charts and OpenFootAPI plan, source-rights, coverage, freshness and acceptance decisions. No plan was purchased and no source was promoted.

### Latest regression checkpoint
- Exact PR #5 head: `a220f13b8efef42b8f3fa8b8a45c3fc95062a527`.
- Python regression: **248 passed, 1 skipped** ([run 49104999462](https://github.com/ufukblt/Futbol/actions/runs/49104999462)).
- Source collector tests: **32 passed** ([run 49104999470](https://github.com/ufukblt/Futbol/actions/runs/49104999470)).
- Both workflows succeeded. The skipped test still requires a normalized canonical-ID snapshot not available in the repository.
- The two provider acceptance workflows are manual and remain unrun; regression tests are mocked and do not count as live provider coverage. No API credentials, purchases, model changes, locks, merges or Phase 2 work occurred.


### Follow-up documentation checkpoint
- Exact PR #5 head after recording this log: `3ede05efd67d207f2f2fa7b87cb442c98991c378`.
- Python regression: **248 passed, 1 skipped** ([run 49105074467](https://github.com/ufukblt/Futbol/actions/runs/49105074467)).
- Source collector tests: **32 passed** ([run 49105074590](https://github.com/ufukblt/Futbol/actions/runs/49105074590)).
- Both succeeded. The manual Football Charts and OpenFootAPI provider workflows remain unrun; this checkpoint is code/test verification only.


## 21. Free-source re-audit and candidate rejection/qualification — 2026-12-13

- Re-audited the source plan under the explicit constraint: **free sources only; no paid Developer tier, paid trial, or provider purchase**.
- 11footy was rejected as not yet downloadable: repository CHANGELOG remains Unreleased; the advertised database/CSV files are excluded from git and expected as release assets, but no public data payload has passed download/checksum/coverage validation. Its stated CC BY-NC 4.0 licence is non-commercial.
- openplay is a strong historical xG/event candidate: published five-league coverage is 99.74–99.98% across 2014/15–2025/26, with shot-level xG and lineups. It is a preview snapshot, not 2026/27 live data. Its CC BY 4.0 claim is noted, but original event-provider rights are not identified/cleared in the reviewed README; no model ingestion until rights and checksum/payload QA are resolved.
- XG Mind GitHub CSV was actually fetched and parsed: 25,595 rows overall; 7,601 rows across the five target leagues; target-league latest date 2026-11-08. It supplies team-level match xG and basic match stats, not shot-level xG or current data; its published 30-day lag means it cannot close current xG freshness. GitHub row count and earlier Harvard Dataverse catalogue description differ and need version reconciliation.
- Current Open-Matchday 2026/27 result CSVs were actually fetched and parsed: PL 140 (latest 6 Dec), La Liga 151 (7 Dec), Bundesliga 109 (11 Dec), Serie A 141 (11 Dec), Ligue 1 118 (11 Dec). It remains a result/fixture cross-check only; no xG, lineups, injuries, odds or play-by-play, and upstream rights remain subject to provider terms.
- OpenFootball football.json is CC0 and covers the five leagues' fixtures/results, but upstream source freshness is not guaranteed daily. Retain only as a secondary results check.
- football-data.co.uk was excluded from automated model ingestion because its own terms prohibit use in automated AI/data-training products and restrict its free data to private individuals. PitchAPI was excluded because its own terms state it is not a licensed feed for betting integration. API-Football free tier is 100 requests/day with variable feature coverage; its xG field is not accepted as a true shot-level xG model. StatsBomb remains a selected research-only benchmark, not full five-league coverage.
- No source in this pass closes current five-league xG, lineups, injury, bookmaker odds and referee coverage simultaneously. No provider has been promoted to production/model inputs.
- Updated V64_DEEP_SOURCE_RESEARCH_2026-12-13.md with detailed coverage, licence, freshness, and acceptance decisions. No model code, weights, historical archive, locks, secrets, paid plans, merges, deployment or Phase 2 work changed.



### XG Mind league-country crosswalk correction — 2026-12-13

- A second pass grouped XG Mind rows by both league name and country, avoiding false inclusion of similarly named competitions in other countries.
- Corrected five-league total: **6,719** rows, not 7,601. Country-specific totals: England Premier League 1,432; Spain La Liga 1,469; Germany Bundesliga 1,170; Italy Serie A 1,450; France Ligue 1 1,198.
- Of these, **500** rows fall on/after 2026-08-01 (PL 100, La Liga 119, Bundesliga 81, Serie A 110, Ligue 1 90). All five latest dates remain 2026-11-08.
- Updated the deep source research report with the corrected country-qualified counts. No source was promoted and no model inputs changed.



## 22. XG Mind source merge and xG-only draft forecasts — 2026-12-13

- Preserved the user's existing XG Mind 2026-12-04 team-state snapshot as data/xgmind/bootstrap_team_state_2026-12-04.csv with a SHA-256/licence/provenance manifest. It contains 96 current five-league teams; every team has 10 valid xG observations and latest team xG dates from 20–28 Nov.
- Added seven explicit source-specific aliases to complete exact mapping at 96/96 current teams. No fuzzy team matching.
- Added the bootstrap prior builder with CSV checksum validation, CC BY 4.0 validation, canonical team mapping, strict input-cutoff and kickoff gates, per-team 45-day freshness, and missing-data HOLD semantics.
- Added XGMind league home/away xG baselines from the same provider's 6,719-row public archive. The source retrieval time and archive SHA-256 are recorded; baselines are not mixed with Sportmonks/xGTables.
- Added score_xgmind_priors.py, which scores eligible bootstrap or live-archive prior features into a separate xG-only Poisson distribution. Output status is DRAFT_XG_ONLY_NOT_LOCKED.
- Integrated both XG Mind input paths into offline_model_engine.py: --xgmind-bootstrap and --xgmind-live-priors. The engine rejects simultaneous provider inputs, checks source snapshots against the input cutoff, and emits Harman50 only when the separate Form component is fresh. No Form, Harman50, V26 weights or frozen predictions were changed.
- Live run [49108626111](https://github.com/ufukblt/Futbol/actions/runs/49108626111), artifact ID 16673677626, completed successfully:
  - Public lagged archive: 6,719/6,719 paired-xG rows, latest match 8 Nov (35-day lag), 61 xG-only draft forecasts.
  - 4 Dec bootstrap: 96/96 teams exact-mapped, 137 xG-only draft forecasts within the strict current input cutoff and 45-day team-age gate.
  - Bootstrap per league: PL 52, La Liga 26, Bundesliga 15, Serie A 32, Ligue 1 12.
  - Public archive per league: PL 16, La Liga 15, Bundesliga 12, Serie A 15, Ligue 1 3.
  - All 61 public-archive fixture IDs overlap the bootstrap set; bootstrap adds 76 fixtures. On the 61 overlaps, mean absolute lambda difference was 0.212 home / 0.221 away; top-score agreement 59%. Kept the snapshots separate; no averaging.
  - QA passed for unique IDs per file, positive lambdas, normalized 1X2 probabilities, kickoff after cutoff, latest xG strictly before kickoff, and age <=45 days.
- Tests: Python regression 289 tests, 1 pre-existing skip ([49108630449](https://github.com/ufukblt/Futbol/actions/runs/49108630449)); source collector 32 passed ([49108630411](https://github.com/ufukblt/Futbol/actions/runs/49108630411)); Offline Model QA 76 passed ([49108475510](https://github.com/ufukblt/Futbol/actions/runs/49108475510)).
- The xG source discovery/fixture merge blocker is resolved for the current 45-day window. Production rights/provenance sign-off, independent walk-forward calibration, refresh before the bootstrap expires, and genuine prospective locks remain open.
- No paid API, developer plan, paid trial, merge, deployment, model promotion or changes to the 529-match legacy archive.

