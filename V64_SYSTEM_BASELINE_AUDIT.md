# V64 System Baseline Audit

Date: 2026-12-13  
Repository: `ufukblt/Futbol`  
Implementation branch: `v64-full-system-completion`  
Base: V63 PR #2 head `212bc1c12c5a0241ac9c06b89bd9c25850efe7fa`  
Production decision: **HOLD / RESEARCH ONLY**

## 1. Repository and branch integrity

- Main branch was not modified.
- V63 draft PR #2 remains open and unmerged.
- V64 work is isolated on a new branch created from the latest V63 PR head.
- Existing canonical workbook, historical archives and model weights have not been modified by this V64 baseline work.

## 2. Existing verified components

- Open-Matchday collector: `collect_free_data.py`
- ESPN scoreboard and summary collectors: `collect_espn_scoreboard.py`, `collect_espn_summaries.py`
- Fixture reconciliation for Open-Matchday ↔ ESPN: `reconcile_fixtures.py`
- Normalization and source observations: `adapt_source_snapshots.py`
- Coverage/freshness report: `build_source_quality_report.py`
- OpenFootball independent collector: `openfootball_collector.py`
- Chronological research engine: `offline_model_engine.py`
- Append-only forecast storage and separate audit: `forecast_locker.py`
- Prospective lock gates: `create_prospective_locks.py`
- Private provider collectors/probes: PitchAPI and StrikerAPI modules and manually triggered workflows.

## 3. Latest persisted source coverage inspected

Snapshot timestamp: 2026-12-12 22:05 UTC.

- Fixtures: 1,752 across the five leagues.
- Normalized observations in strict adapter output: 12,440.
- Orphan observations: 0.
- Missing/invalid observation timestamps: 0.
- ESPN comparison: 90 name/date candidates in the 15-day window; 1,662 fixtures were outside the comparison window. The 90 are not promoted to strict verified joins; the old report predates V64's freshness and 15-minute kickoff gate.
- Whole-league completed-match detailed statistics coverage: approximately 35.3%–39.7% depending on league in the measured normalized source-quality report.
- xG, xGA, big chances, confirmed/probable lineups, injuries/availability and bookmaker odds/movement: no verified populated observations in that normalized snapshot.

The observation-row completeness percentages must not be misreported as full fixture coverage.

## 4. Provider and licensing blockers

- Open-Matchday is documented upstream as informational/non-commercial with attribution and underlying provider rights. It is not cleared as a commercial feed.
- OpenFootball declares CC0/public-domain data, but the 2026/27 files were last changed upstream on 2026-09-22 and are stale against the 72-hour gate.
- XGMind is lagged historical research data, not a fresh matchday feed.
- 11footy carries CC BY-NC 4.0 restrictions; no commercial or public raw-data distribution.
- StrikerAPI requires the account owner's private API key; no key was available to this run. Its free allowance is limited and provider-derived data must not be publicly redistributed.
- PitchAPI remains excluded from the betting-oriented input path pending written clarification of the provider's stated restrictions.
- No verified fully open, current, timestamped five-league odds feed was found in the existing audit.
- Official referee appointment pages exist, but match-specific coverage and historical referee-card joins remain unverified.

## 5. Model and forecast limitations

- Form, xG and Harman50 are separate in the research engine.
- The current repository research engine is not parity-verified with the canonical V26 workbook model.
- The venue argument in the research engine's recent-form helper is not currently applied as a venue filter; venue-aware behavior must not be claimed.
- No genuine prospective forecast locks were created in the V63 public runner because the private canonical workbook was absent.
- Passing unit/offline tests does not prove live provider coverage, model accuracy or profitability.

## 6. V64 implementation started

- Added a league- and source-specific alias registry. OpenFootball and Open-Matchday maps cover 96/96 enumerated teams across all five leagues; ESPN covers 94/96 teams observed in the persisted 15-day window. AJ Auxerre and Toulouse FC remain unobserved for ESPN. Counts and evidence are in team_alias_coverage_report.json.
- Added a conservative OpenFootball ↔ Open-Matchday reconciliation module.
- The new module blocks STALE, UNKNOWN and FUTURE OpenFootball content from verification; it compares exact league/date/home-away identity and scores without fuzzy matching.
- Added tests for score conflicts, stale source blocking, ambiguous duplicate candidates and unapproved aliases.
- The current V64 branch lacks openfootball_snapshots/latest.json; a fresh OpenFootball snapshot is not available for score reconciliation. The 2026/27 upstream roster file commit is stale (2026-09-22), so score conflicts remain NOT_EVALUATED/null.

### Venue-aware model candidate

- The repository research engine's existing venue parameter is unused; this was already disclosed by the V63 audit.
- Added `venue_aware_model_candidate.py` as a separate, non-promoted challenger. It uses home-team home matches and away-team away matches, has strict prior-date filtering, requires minimum venue samples, and preserves missing xG.
- The original baseline engine and model weights remain untouched. The challenger is `NOT_EVALUATED` and cannot be treated as a model improvement until a same-sample chronological comparison is completed on the canonical workbook.
- Added six focused regression tests to CI.

## 7. V64 additional implementation

- Added normalized SQLite schema migration and database immutability tests.
- Added structured xG and odds source registries and canonical data dictionary.
- Added distinct fixture-reconciliation and score-conflict report files.
- Earlier CI run `49038545425` passed 104 tests. Later CI run `49040473815` passed 155 tests and `49040473670` passed 30 tests on commit `d9b088de`; subsequent commits added the freshness-gated adapter and team history helper and require the newest run to finish before this audit can close.

## 8. Remaining critical gates

1. Run the new reconciliation against a genuinely fresh OpenFootball snapshot.
2. Expand and review aliases for all five leagues; no bulk fuzzy approval.
3. Obtain and run private StrikerAPI probe with owner-managed secret, within provider credit cap.
4. Resolve PitchAPI intended-use permission in writing or keep excluded.
5. Access the private canonical workbook in a controlled environment and verify V26 model parity.
6. Collect point-in-time xG and test coverage before any xG model promotion.
7. Obtain lawful timestamped lineup, availability, odds and referee inputs or preserve UNKNOWN.
8. Build at least 100 genuine pre-kickoff immutable locks, 20 per league and three chronological windows.
9. Validate corner/card/shot models on eligible historical data.
10. Complete all release gates; until then remain HOLD.

## Evidence classification

- Repository facts and CI outcomes are directly verifiable from GitHub.
- Source coverage figures refer to the persisted 2026-12-12 snapshot, not a live 2026-12-13 refresh.
- Provider coverage is not claimed without credentials and returned payloads.
- This baseline audit is not a release approval.


## Phase 1 continuation audit (2026-12-13)

- V64 PR #3 remains draft and unmerged; base is v63-prospective-lock-readiness. No main-branch write was performed.
- CI run 49039252619 failed 1 of 116 tests because the stale-source test expected SOURCE_STALE while the implementation emitted SOURCE_OPENFOOTBALL_STALE. The test assertion was corrected; a green rerun is pending.
- The Library copy of 2026_27_Futbol_Model_Merkezi_v11_ZAMAN_DUYARLI_TAKIM_GUCU.xlsx was inspected: Mac_Duzeyi is 529 rows × 14 columns, no exact duplicate rows. It was not modified.
- Added source-aware team/player/referee statistics in migration 002 and source-record provenance/license/validation fields across evidence tables in migration 004. UTC guards are applied in migration 002_v64_team_statistics_utc.sql.
- Added V64_DATA_QUALITY_REPORT.md and V64_DATABASE_SCHEMA_REPORT.md. Current source-quality evidence: 1,752 fixtures, 11,126 observation rows, 0 orphan rows, 0 invalid/missing observation timestamps. Per-league detailed stats coverage: PL 140/380, La Liga 151/380, Bundesliga 108/306, Serie A 140/380, Ligue 1 117/306.
- V64 CI now confirms 90 strict Open-Matchday↔ESPN fixture identity/kickoff joins with fresh snapshots and ≤15-minute kickoff delta; 1,662 fixtures are outside the comparison window.
- team_alias_registry_v64.json contains explicit OpenFootball, Open-Matchday and ESPN aliases for all five leagues. Roster coverage is 96/96 OpenFootball, 96/96 Open-Matchday, 94/96 ESPN observed-window teams. Ligue 1 AJ Auxerre and Toulouse FC are unresolved for ESPN.
- openfootball_snapshots/latest.json is absent from V64; independent score conflict count is NOT_EVALUATED (null), not zero.
- Full 1,752-fixture database import, migration checksums, complete OpenFootball alias master data and strict live source verification remain open. A migration-name ledger is implemented.

- Alias registry was expanded to complete OpenFootball and Open-Matchday team rosters in all five leagues; ESPN covers all observed teams in the 15-day snapshot window except two Ligue 1 clubs. See the machine-readable roster evidence report.
- The dedicated additive migration 002_v64_team_player_referee_stats.sql defines team_statistics, player_statistics and referee_assignments; 002_v64_team_statistics_utc.sql applies UTC timestamp guards. The initial core migration was kept free of a duplicate team_statistics definition.


## Follow-up migration/provenance update

Migration 004 adds source_record_id and source_url plus event/capture timestamps, license status and validation status where applicable across match results, team/player statistics, referee assignments, xG, odds, lineups and availability. Regression tests assert these metadata columns exist. The 529-row canonical workbook has SHA-256 `20d12d701f64a0117461baedb4227410a090c152de518a07169cceed56e936d2`; its Mac_Duzeyi sheet has 529 rows, 0 duplicate league/date/home/away keys, 0 missing home/away xG rows and 0 negative xG rows. It was not modified.


## Phase 1 verification addendum — 2026-12-13

- Original Library workbook `2026_27_Futbol_Model_Merkezi_v11_ZAMAN_DUYARLI_TAKIM_GUCU.xlsx` was read-only inspected: `Mac_Duzeyi` contains 529 data rows, 529 unique league/date/home/away keys, 0 duplicates, 0 missing home/away xG and 0 negative xG. SHA-256: `20d12d701f64a0117461baedb4227410a090c152de518a07169cceed56e936d2`. No edits were made.
- Added deterministic canonical match ID generation and changed the normalized SQLite importer to map external source match keys to the generated canonical IDs.
- Added fixture/observation data-quality validators; missing/unknown records can be structurally valid but are explicitly not model-eligible.
- Open-Matchday ↔ ESPN reconciliation now requires fresh timezone-aware source manifests and a kickoff delta within 15 minutes before MATCHED. Unit tests cover stale/naive snapshots and kickoff conflicts.
- SQLite now includes team/player/referee tables, source-record provenance migrations, UTC guards and a migration-name ledger. Full 1,752-row production import remains unrun.
- Machine-readable Phase 1 fixture and score-conflict status files record NOT_RUN / NOT_COMPUTABLE where OpenFootball snapshot evidence is absent. No zero conflict claim is made.
- See `V64_DATA_QUALITY_REPORT.md`, `V64_DATABASE_SCHEMA_REPORT.md` and updated `V64_FIXTURE_RECONCILIATION_REPORT.md`.

## Phase 1 feature and provenance continuation

- `team_match_history.py` computes last-5/last-10 overall and venue splits, goals-for/goals-against and rest days using only completed prior fixtures captured by prediction cutoff. Incomplete windows remain NULL; Open-Matchday features remain restricted/research-only and are not model eligible.
- `adapt_source_snapshots.py` now rejects legacy v1 candidate reports and requires a fresh v2 reconciliation with both source snapshots marked FRESH and kickoff delta within 15 minutes before creating ESPN links.
- Normalized importer maps external source match keys to deterministic canonical match IDs and preserves full-time/half-time results and provenance fields. Full 1,752-row import has since passed in an ephemeral CI SQLite database; no durable production DB has been committed.


- Latest verified V64 regression CI: 168 tests passed, run https://github.com/ufukblt/Futbol/actions/runs/49041530634.


## Alias roster evidence update (2026-12-13)

- Retrieved the five OpenFootball 2026/27 JSON files through the GitHub repository API and enumerated distinct team names. Their common upstream commit is `e6744429ee395bc86f247348c6184bb08d4eb361`, committed `2026-09-22T09:33:49Z`; this is stale against the 72-hour gate. The roster is suitable for identity crosswalk construction only, not live score verification.
- OpenFootball alias roster coverage: 96/96 teams across the five leagues.
- Open-Matchday source fixture roster coverage: 96/96 unique canonical teams (the Ligue 1 CSV includes two Rennes spellings mapped to one canonical team).
- ESPN persisted scoreboard window roster coverage: PL 20/20, La Liga 20/20, Bundesliga 18/18, Serie A 20/20, Ligue 1 16/18 (88.89%). AJ Auxerre and Toulouse FC were not observed in the 15-day ESPN event window; they remain unresolved for ESPN, not guessed.
- Machine-readable counts and file blob SHAs are in `reconciliation_reports/team_alias_coverage_report.json`.


## Strict snapshot reconciliation addendum — CI run 49041530634

- Open-Matchday and ESPN manifests both FRESH under the 72-hour gate.
- Strict 15-minute kickoff reconciliation: 90/90 MATCHED in the current ESPN comparison window.
- Normalized output: 1,752 fixtures, 12,440 observations, 0 orphans and 0 missing/invalid timestamps.
- Full 1,752-fixture SQLite temporary-database import passed; 0 orphan foreign keys.
- CI: 168 tests passed; strict reconciliation and normalized QA step passed.
- OpenFootball manifest remains absent; score-conflict count remains null / NOT_COMPUTABLE.

## Latest PHASE 1 validation evidence (2026-12-13)

- Python regression CI run [49041017445](https://github.com/ufukblt/Futbol/actions/runs/49041530634): **168 tests passed**.
- Source collector CI run [49041017465](https://github.com/ufukblt/Futbol/actions/runs/49041017465): **31 tests passed**.
- Strict PR snapshot reconciliation and normalized QA ran successfully in the Python regression workflow:
  - Open-Matchday snapshot: FRESH; ESPN snapshot: FRESH.
  - 1,752 normalized fixtures; league counts 380 / 380 / 306 / 380 / 306.
  - 12,440 normalized observations; 0 orphan rows; 0 invalid/missing observation timestamps; 165 source-field/league groups.
  - Strict Open-Matchday ↔ ESPN fixture matches: 90 total — Premier League 27, La Liga 19, Bundesliga 17, Serie A 19, Ligue 1 8. These are exact fixture identity/kickoff joins, not score-result verification.
- OpenFootball 2026/27 roster alias map now covers 96/96 roster teams, and Open-Matchday 96/96 unique canonical teams. ESPN's persisted 15-day scoreboard window covers 94/96; Ligue 1 AJ Auxerre and Toulouse FC remain UNKNOWN/unobserved.
- OpenFootball roster evidence is still stale (upstream commit 2026-09-22), so independent score conflict count remains NOT_EVALUATED / null, not zero.
- The 529-row canonical workbook was independently re-read; SHA-256 remains `20d12d701f64a0117461baedb4227410a090c152de518a07169cceed56e936d2`; 529 unique league/date/home/away keys, 0 duplicates, 0 missing xG pairs, 0 negative xG pairs. It remains unmodified and has not been imported into the new SQLite database.
- Main remains unchanged. PR #3 remains draft/unmerged. No model coefficients or baseline model files were changed by PHASE 1.

**Decision remains PARTIALLY COMPLETE / HOLD.** Live score verification, all-source ESPN roster completeness, full canonical database import, licensed current xG/lineup/availability/odds feeds and prospective release gates remain open.

## Full normalized SQLite import proof (2026-12-13)

CI run [49041530634](https://github.com/ufukblt/Futbol/actions/runs/49041530634) imported the persisted normalized snapshot into a temporary SQLite database: 1,752/1,752 fixtures; 10,946/11,126 observations imported; 180 skipped for missing source SHA-256 or timezone-aware capture provenance; 661 match results; 1,312 team-stat rows; 0 unmapped leagues; SQLite integrity `ok`; foreign-key check empty. This is a successful ephemeral CI import, not a persistent production deployment.


## Latest verified Phase 1 CI evidence

- Pull-request CI run https://github.com/ufukblt/Futbol/actions/runs/49041530634 passed 168 tests on commit 4658a5baee1ec7a7a2d8cbc0335932d36ce52970.
- The same run executed strict V2 Open-Matchday↔ESPN reconciliation: both source snapshots FRESH; 90 matches within the 15-minute kickoff gate (PL 27, La Liga 19, Bundesliga 17, Serie A 19, Ligue 1 8); 1,752 fixtures; 12,440 observations; 0 orphan rows; 0 invalid timestamps.
- Full SQLite snapshot import test: 1,752/1,752 fixtures, 10,946 observations imported, 180 skipped for missing provenance, 661 results and 1,312 team-stat rows; database integrity and FK checks passed.
- These results prove the two-source fixture-identity path and structural import only. They do not verify OpenFootball score conflicts, all-season coverage, commercial rights, current xG/lineup/odds data or production model eligibility.


## Final Phase 1 engineering evidence — 2026-12-13

This section supersedes earlier intermediate statements about alias coverage and whether the full normalized SQLite import had been tested.

- Repository branches: `main` unchanged; V63 branch unchanged; V64 work remains on `v64-full-system-completion`. PR #3 remains draft and unmerged, based on V63.
- Latest verified V64 head: `4658a5baee1ec7a7a2d8cbc0335932d36ce52970`.
- Latest Python regression CI: [run 49041530634](https://github.com/ufukblt/Futbol/actions/runs/49041530634), 168 tests passed.
- Latest source collector CI: [run 49041321962](https://github.com/ufukblt/Futbol/actions/runs/49041321962), 31 tests passed.
- Strict Open-Matchday ↔ ESPN identity/kickoff joins: 90 total (PL 27, La Liga 19, Bundesliga 17, Serie A 19, Ligue 1 8). This is not independent score verification.
- OpenFootball and Open-Matchday identity roster maps: 96/96 teams in each source across five leagues. OpenFootball source commit is stale (2026-09-22); roster map is not current result evidence.
- ESPN observed-window roster: 94/96; Ligue 1 AJ Auxerre and Toulouse FC remain UNKNOWN/unobserved.
- Latest normalized adapter output: 1,752 fixtures, 12,440 observations, 0 orphans, 0 invalid/missing timestamps, 165 source-quality groups.
- Full temporary SQLite import: 1,752 fixtures; 10,946 observations imported; 180 skipped for missing/invalid provenance; 661 results; 1,312 team-stat rows; integrity and foreign-key checks passed.
- Canonical 529-match workbook read-only integrity: 529 unique league/date/home/away keys, 0 duplicate keys, 0 missing home/away xG pairs, 0 negative xG; SHA-256 unchanged at `20d12d701f64a0117461baedb4227410a090c152de518a07169cceed56e936d2`.
- No workbook/model coefficient/prediction archive was changed. No model weights were promoted.
- OpenFootball score reconciliation remains NOT_EVALUATED/null because no fresh eligible OpenFootball result snapshot is available. The 90 ESPN links are fixture identity only.
- Production database deployment, lawful current xG/lineup/availability/odds/referee inputs, V26 parity, prospective locks and production release gates remain open.

**Phase 1 decision: ENGINEERING SUBSYSTEMS TESTED; SOURCE/LICENSING AND PRODUCTION GATES OPEN. HOLD.**


## Superseding Phase 1 verification — 2026-12-13

The latest branch CI verified the current five-league normalized pipeline:
- Python regression: 168 tests passed; source collectors: 31 tests passed.
- Fresh Open-Matchday ↔ ESPN strict fixture identity joins: 90/90 (PL 27, La Liga 19, Bundesliga 17, Serie A 19, Ligue 1 8), kickoff delta <=15 minutes.
- Normalized output: 1,752 fixtures, 12,440 observations, 0 orphan rows, 0 invalid/missing timestamps, 165 quality groups.
- Temporary SQLite import: 1,752 fixtures, 12,440 observations, 661 results, 1,312 team-stat rows; integrity OK, no FK violations.
- Alias roster inventory: OpenFootball 96/96 and Open-Matchday 96/96; ESPN 94/96 in observed window. AJ Auxerre and Toulouse FC remain UNKNOWN/unobserved.
- OpenFootball upstream files remain stale at 2026-09-22; score conflict count is NOT_EVALUATED/null.
- Canonical 529-match workbook independently re-read: 529 unique rows, no duplicates, no missing/negative xG; SHA-256 unchanged.

The latest test/import evidence does not change the release decision. Current licensed xG, lineup/availability, odds, referee, persistent production DB, restore rehearsal, V26 parity and prospective locks remain open. **PHASE 1 remains PARTIAL / HOLD; PHASE 2 must not start.**


## Superseding latest PR CI evidence — 2026-12-13

Latest verified PR head: bdb914495894e81aae77fe96bbbed8efebff5579.

- Python regression + strict snapshot QA: [run 49041397884](https://github.com/ufukblt/Futbol/actions/runs/49041397884) — 168 tests passed; strict reconciliation/normalized QA passed.
- Source collector suite: [run 49041397869](https://github.com/ufukblt/Futbol/actions/runs/49041397869) — 31 tests passed.
- Strict Open-Matchday↔ESPN fixture identity joins: 90 (PL 27, La Liga 19, Bundesliga 17, Serie A 19, Ligue 1 8); both snapshots FRESH; kickoff tolerance <=15 minutes.
- Normalized snapshot: 1,752 fixtures; 12,440 observations; 0 orphan rows; 0 invalid/missing timestamps; 165 source-quality groups.
- Full temporary SQLite import: 1,752/1,752 fixtures; 12,440/12,440 observations; 661 match-result rows; 1,312 team-stat rows; 0 skipped observations; 0 unmapped leagues; SQLite integrity and foreign-key checks passed.

This supersedes the earlier intermediate CI import result of 10,946/11,126 observations with 180 provenance skips. The latest adapter snapshot now preserves provenance for all 12,440 imported observations. The 529-match Library workbook remains separate and unmodified.



## Final superseding V64 head verification — 2026-12-13

- Branch head: `4658a5baee1ec7a7a2d8cbc0335932d36ce52970`; PR #3 remains draft and unmerged, based on V63.
- Main branch was not modified. No workbook/model coefficient changes are present in the PR file list.
- CI [49041530634](https://github.com/ufukblt/Futbol/actions/runs/49041530634): 168 tests passed; strict reconciliation, normalization and full temporary SQLite import passed.
- Source collector CI [49041533966](https://github.com/ufukblt/Futbol/actions/runs/49041533966): 31 tests passed.
- Import: 1,752 fixtures, 12,440 observations, 661 result rows, 1,312 team-stat rows; no provenance skips, unmapped leagues or FK violations.
- Strict Open-Matchday ↔ ESPN joins: 90 (PL 27, La Liga 19, Bundesliga 17, Serie A 19, Ligue 1 8), fresh snapshots, kickoff <=15 minutes.
- Alias roster inventory: OpenFootball 96/96, Open-Matchday 96/96, ESPN 94/96 in its observed window. ESPN Ligue 1 AJ Auxerre and Toulouse FC remain UNKNOWN/unobserved.
- The committed normalized source-quality JSON is a distinct older snapshot (11,126 observations); 12,440 is the CI-generated adapter output.
- OpenFootball 2026/27 upstream snapshot remains stale at 2026-09-22; fixture/score reconciliation and score-conflict counts remain NOT_EVALUATED/null.
- Canonical Library workbook re-read: 529 rows, 529 unique keys, 0 duplicate keys, 0 missing xG pairs, 0 negative xG rows; SHA-256 unchanged.

**Decision: PHASE 1 PARTIAL / HOLD.** Engineering and integration tests pass, but source verification, OpenFootball score comparison, ESPN roster gaps, persistent DB/restore drill, licensing, V26 parity and prospective locks remain unresolved. Do not start Phase 2.


## Final verified CI checkpoint — 2026-12-13

- PR run: https://github.com/ufukblt/Futbol/actions/runs/49043065457 (commit cb02b50506d88fc6149d8eeeb1e857a7b7ea8e5b): **177 Python tests passed**, strict snapshot reconciliation and normalized QA passed.
- Source collector run: https://github.com/ufukblt/Futbol/actions/runs/49043069502: **31 tests passed**.
- Real SQLite snapshot import: 1,752/1,752 fixtures; 12,440/12,440 observations; 661 results; 1,312 team-stat rows; 0 skipped; 0 unmapped leagues; integrity and foreign-key checks clean.
- Strict Open-Matchday↔ESPN identity/kickoff joins: 90 (PL 27, La Liga 19, Bundesliga 17, Serie A 19, Ligue 1 8); both snapshots FRESH; <=15-minute kickoff delta.

This is the latest completed passing PR checkpoint at the time of this report. Any newer branch head still requires its own completed CI run before merge.


## Superseding final Phase 1 CI evidence — 2026-12-13

- Verified V64 PR head: `cb02b50506d88fc6149d8eeeb1e857a7b7ea8e5b`.
- Python regression and strict snapshot QA: [run 49043065457](https://github.com/ufukblt/Futbol/actions/runs/49043065457), **177 tests passed**.
- Source collector regression: [run 49043069502](https://github.com/ufukblt/Futbol/actions/runs/49043069502), **31 tests passed**.
- Temporary SQLite integration: 1,752/1,752 fixtures; 12,440/12,440 observations; 661 results; 1,312 team-stat rows; 0 provenance skips; 0 unmapped leagues; integrity OK; foreign-key check clean.
- Migrations 006–008 add relational consistency, internal-vs-provider record identity and UTC timestamp guards for participant evidence.
- This does not change the unresolved OpenFootball score reconciliation, licensing, live xG/lineup/availability/odds/referee, persistent deployment or prospective-lock blockers.


## Latest superseding Phase 1 checkpoint — 2026-12-13 00:05 UTC

- Code head tested: `e8df2cabdd51fcd9e736da2be4e6ed559b7d1089`.
- Python + strict snapshot QA: 180 tests passed ([49043648607](https://github.com/ufukblt/Futbol/actions/runs/49043648607)).
- Source collector regression: 31 tests passed ([49043648648](https://github.com/ufukblt/Futbol/actions/runs/49043648648)).
- SQLite strict adapter import: 1,752 fixtures, 12,398 observations, 661 results, 1,312 team-stat rows; zero skipped, zero unmapped, integrity/FK clean.
- Strict Open-Matchday ↔ ESPN reconciliation: 69 MATCHED, 3 OUTSIDE_ESPN_EVENT_WINDOW, 0 true team-pair mismatches, 0 ambiguous, 0 kickoff conflicts.
- Phase 2 artifacts are excluded from the final Phase 1 tree and CI enforces this boundary.
