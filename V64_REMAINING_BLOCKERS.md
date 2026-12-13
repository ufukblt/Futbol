# V64 Remaining Blockers

Status: **OPEN — production HOLD**.

| Blocker | Current evidence | Required closure evidence |
|---|---|---|
| OpenFootball result freshness | CC0 data and 96/96 team roster map, but 2026/27 source file content commit remains 22 Sep 2026 (stale) | Fresh per-file content commit <=72h, then exact fixture and score reconciliation |
| OpenFootball score conflicts | NOT_EVALUATED / null; no eligible fresh OpenFootball result pair | Actual three-source comparison with verified fixture identity |
| ESPN roster coverage | 94/96 teams observed in the persisted event window; AJ Auxerre and Toulouse remain unknown | Fresh official/authorized roster evidence; never infer |
| Full ESPN fixture horizon | Baseline main run had 72 events and 3 Open-Matchday fixtures outside the ESPN window; feature branch has 21-day horizon code but no live dispatch evidence | Feature-branch live run and exact 21-day reconciliation |
| Open-Matchday result completeness | 21 fixtures from 12 Dec remain overdue and `SCHEDULED_OR_UNKNOWN` across all five leagues (PL 4, La Liga 4, Bundesliga 5, Serie A 3, Ligue 1 5); all leagues currently ineligible for Form locks | Resolve every overdue fixture to verified completed score or explicit postponed/cancelled/abandoned state; fresh per-league result snapshots |
| Current xG/xGA | 0 xG observations in the 13 Dec normalized live-fixture snapshot. Existing user archive: 529 xGTables/Sportmonks match rows (15 Aug–21 Nov) with complete paired xG. Existing 4 Dec XG Mind CC BY 4.0 snapshot: 1,667 valid five-league xG rows through 28 Nov, 3 missing. Current public XG Mind CSV: 6,719 five-league historical rows, 500 from 2026/27 through 8 Nov. These are historical/lagged inputs, not live xG for the latest matches. xGTables explicitly prohibits automated copying/collection of its 2026/27 data. | Use CC BY 4.0 XG Mind lagged archive with snapshot SHA/time, exact source-team alias mapping, strictly prior match dates, and 45-day per-team freshness gate. Keep xGTables/Sportmonks legacy values source-separated; no averaging. New collector/tests added; CI and real source run plus prior-feature coverage QA remain required before model integration. |
| Confirmed/probable lineups | 0 verified current normalized lineup observations | Official team sheets or licensed provider response with publish/capture timestamps and exact fixture joins |
| Injuries/suspensions | 0 verified evidence-backed current records | Official/authorized evidence, reason codes and timestamps; absence is not an injury |
| Odds/open-close movement | 0 verified bookmaker odds observations; EV disabled | Licensed timestamped bookmaker/market/selection history and genuine open/close evidence |
| Referee/card history | Current match-specific referee assignments unverified | Exact fixture assignments and referee history with source timestamps |
| Persistent SQLite production archive | Disposable 529-match mirror backup/restore SHA-256 rehearsal passed; not the full V64 schema or persistent deployment | Full V64 schema import, owner-controlled persistent deployment, encryption, scheduled off-site backup, restore drill and count reconciliation |
| V26 model parity in live lock pipeline | Retrospective chronological replay reproduced 303 V26 rows and 102 V27 rows closely; current lock engine is still the separate repository Form/xG/Harman research engine | Explicit V26 lock-engine integration and independent prospective parity evidence; keep model families separate |
| Three-window validation | Matched retrospective 301-fixture comparison across Form/xG/Harman50/V26 completed; V26 led LL/Brier in three windows but Harman50 led overall 1X2 accuracy | 100+ genuine immutable prospective locks across >=3 chronological windows, per-league metrics and bootstrap intervals |
| Scoreline calibration | Historical retrospective comparison only; exact-score accuracy remains low | Larger genuine out-of-sample score calibration and per-league reliability evidence |
| Corner/card/shot models | Historical and completed-match statistics coverage partial; no validated prospective model | Licensed/eligible data and independent walk-forward metrics |
| Prospective locks | **0 genuine locks**; all five leagues currently blocked by overdue unresolved 12 Dec fixtures | >=100 genuine locks, >=20 per league, across >=3 chronological windows; no synthetic tests count |
| Production release | Critical source, rights, database and prospective gates remain open | Every release gate PASS; no synthetic-test substitution |

## Latest verified evidence — 2026-12-13

- Exact current PR head: `40b66f498a710ccd2095716ece3950f454176152`.
- Python regression suite: **237 passed, 1 skipped** ([run 49103340512](https://github.com/ufukblt/Futbol/actions/runs/49103340512)); source collector suite: **31 passed** ([run 49103340509](https://github.com/ufukblt/Futbol/actions/runs/49103340509)); latest Offline Model QA: **66 passed** ([run 49102942254](https://github.com/ufukblt/Futbol/actions/runs/49102942254)).
- Real main-branch public-source baseline run 49079193912: Open-Matchday 15/15 files; ESPN 75/75 requests, 72 events; 1,752 fixtures; 11,090 normalized observations; zero orphan observations and zero invalid observation timestamps.
- Result data: latest row 6 Dec for Premier League and 11 Dec for the other four leagues. In addition, 21 Dec 12 fixtures remain overdue/unresolved across all five leagues; therefore all five leagues are currently blocked for prospective Form locks.
- Completed-match goals are populated for all current result rows; shots/corners/cards coverage 98.69–100%. These are historical completed-match stats, not xG or future-fixture coverage.
- Current normalized observations contain zero xG/xGA, lineups, injuries/suspensions, bookmaker odds/movement or referee assignments.
- V26 retrospective replay: 303/303 forecasts; home/away lambda MAE 0.0000537643 / 0.0000458865; top-score agreement 303/303. V27 102-row replay also matched closely. The live lock engine remains a separate research model.
- Matched Form/xG/Harman50/V26 retrospective comparison: 301 common fixtures across three windows. V26 led log loss/Brier in each window; Harman50 led overall 1X2 accuracy. No blending or production promotion.
- Disposable SQLite restore rehearsal: 529 match/xG rows, exact backup/restore hash, integrity/FK checks clean, wrong digest rejected. This is not persistent production DB validation.
- Added `audit_result_completeness.py` to produce sanitized per-league overdue-result reports in both scheduled snapshots and the manual free-source probe. The feature-branch daily workflow was skipped by its main-only guard; the manual free-source probe has not been dispatched. Added `pitchapi_coverage_report.py` and a private PitchAPI workflow to measure per-league shot-xG completeness, confirmed/probable lineups and five-match team-history coverage without publishing raw payloads; no API key or live payload has been used.
- Prospective readiness correction: 0 eligible leagues, 0 Form candidates and 0 accepted immutable locks. The previous 22-candidate history-only count is superseded by the overdue-result completeness gate.

## Release boundary

- PR #5 remains Draft / HOLD / unmerged.
- No Phase 2, deployment, main merge or production promotion.
- Do not close blockers based only on unit tests, stale source availability, or inferred values.

## xG recovery checkpoint — 2026-12-13

- Important correction: the 13 Dec normalized live-fixture snapshot has zero xG observations, but this does not mean the user's existing xG archive is empty. The canonical 529-match workbook has 529 paired xG rows (PL 107, La Liga 124, Serie A 114, Bundesliga 88, Ligue 1 96), source-labelled xGTables v1 CSV / Sportmonks, through 21 Nov.
- The existing FUTBOL_MODEL_XGMIND_TAMAMLANDI_QA_V1.xlsx contains a separate XG Mind raw snapshot retrieved 2026-12-04 13:58:52 UTC: 4,000 total rows, 1,670 five-league rows, 1,667 complete xG pairs and 3 missing; latest target-league match date 28 Nov. Harvard Dataverse catalog metadata identifies the XG Mind dataset as CC BY 4.0.
- The current public XG Mind GitHub CSV was fetched and parsed: 25,595 total rows; 6,719 country-qualified rows across the five target leagues; 500 rows from 2026/27 through 8 Nov. Current-season exact-name coverage against the existing V64 team alias registry: 96/96 teams (PL 20/20, La Liga 20/20, Bundesliga 18/18, Serie A 20/20, Ligue 1 18/18). Unmatched identities remain excluded, not guessed.
- The XG Mind public archive states a 30-day distribution lag. Its current five-league latest match date is 8 Nov (35 days old on 13 Dec), so the new collector uses a 45-day per-team xG age ceiling and otherwise returns HOLD. This is a deliberately lagged historical feature source, not current-match xG.
- xGTables' own Data page says 2026/27 Sportmonks figures are not downloadable and may not be copied or collected by automated means. The 529 legacy records remain preserved as a separate user archive; no automated refresh or scrape is permitted from xGTables.
- Exact date/league/home/away overlap between the 529 legacy xGTables rows and the XG Mind 4 Dec snapshot produced 183 exact joins; provider xG values differ (mean absolute difference approx. 0.275 home / 0.210 away). These provider series must remain separate; do not average or overwrite either one.
- Added collect_xgmind_archive.py and test_collect_xgmind_archive.py. The collector fetches only the CC BY 4.0 public XG Mind archive, hashes it, filters the five target leagues by league+country, preserves missing xG, resolves only exact existing aliases, and builds strictly pre-kickoff last-10 team xG priors only when snapshot retrieval precedes kickoff and each team's latest xG match is <=45 days old. It does not write to Form/xG/Harman50/V26 model inputs.
- Updated the manual free-source probe to collect the XG Mind archive, publish coverage/eligibility in the run summary, and retain filtered rows plus prior features as a 30-day audit artifact. No live workflow run has been dispatched; no test pass is claimed yet.
- Decision: XG Mind is the only currently approved public-archive candidate for lagged historical xG ingestion (CC BY 4.0), pending CI and live-run QA. It does not close current xG freshness for matches inside the 30-day distribution lag. The xGTables 529-row archive remains legacy-only.


## XG Mind current CSV coverage recheck — 2026-12-13

- Re-fetched the actual public CSV from the repository raw URL. GitHub reports source file modified at **2026-12-13 11:39:40 UTC**. The exact league+country filter (not league-name-only) yields **6,719** five-league match rows, all with both home/away xG populated: Premier League 1,432; La Liga 1,469; Serie A 1,450; Bundesliga 1,170; Ligue 1 1,198. The latest match date in every league is 8 Nov 2026.
- Current-season (season_year=2026) rows: Premier League 100; La Liga 119; Serie A 110; Bundesliga 81; Ligue 1 90; **500 total**. All **96/96** current-season team names resolve against the existing league-scoped alias registry. No fuzzy aliases were accepted.
- Independent coverage simulation using the actual current CSV, current normalized fixture snapshot and trusted alias registry: within seven days after the source publication timestamp, **43/43** upcoming fixtures meet the collector's minimum two prior xG matches and 45-day latest-team-xG age rule (PL 11/11, La Liga 9/9, Bundesliga 9/9, Serie A 11/11, Ligue 1 3/3). Within 14 days, **61/68** meet the rule; the seven held fixtures are Premier League fixtures whose latest available team xG exceeds the 45-day age limit. This is a coverage simulation, not a dispatched GitHub workflow result.
- Correction to conversational reporting: the earlier 7,601 count used league names without requiring the matching country. The valid source scope is the **6,719** rows above; the repository blocker count was already using the correct league+country filter.
- Current PR #5 head `3aef95ba74ea45417de3031b42989d04ab8d2c9b` CI: Python regression **258 tests passed, 1 skipped** (run `49106898803`); source collector **32 tests passed** (run `49106898810`). Both workflows succeeded. These are code/unit tests, not a live workflow dispatch.
- The manual free-source workflow now includes the XG Mind collector and retains the filtered CC BY 4.0 archive plus prior-feature audit output for 30 days. It has not yet been dispatched. Therefore the actual collector runtime, workflow artifact and real generated `prior_features.csv` remain pending verification.
- Current decision: accept XG Mind only as a lagged historical xG challenger. Do not treat it as current-match xG, do not average with the legacy xGTables/Sportmonks series, and do not promote any xG model. The 529-match archive remains unchanged.