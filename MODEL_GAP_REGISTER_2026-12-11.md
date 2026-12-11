# Model gap register — 2026-12-11

## Scope and safety

This is an audit-only branch. It does not change the canonical workbook, existing forecast history, model weights, or production release decision. Missing values remain missing. No retrospective result is counted as a prospective forecast lock.

## Confirmed source and repository state

1. The active audit session has the canonical `2026_27_Futbol_Model_Merkezi_v11_ZAMAN_DUYARLI_TAKIM_GUCU.xlsx` available as a private mounted file. It was verified at 827,342 bytes with SHA-256 `20d12d701f64a0117461baedb4227410a090c152de518a07169cceed56e936d2`. It is not committed to the public repository and is not automatically available to GitHub Actions. The separate QA workbook `FUTBOL_MODEL_XGMIND_TAMAMLANDI_QA_V1.xlsx` has sheets such as `v25_Rolling_497`, `v25_Forward_120`, and `S41_XGMIND_Raw_Import`; it does not contain `Mac_Duzeyi` and must not be silently substituted.
2. The audit record for the canonical archive reports 529 unique match rows dated 2026-08-15 through 2026-11-21, paired xG present on all 529 rows, and 0 negative xG. The recorded xG provider is xGTables/Sportmonks; this is not an independent second-provider validation.
3. The QA workbook's XG Mind snapshot was retrieved 2026-12-04. It contains 4,000 raw rows, 3,810 rows with valid xG, 190 missing-xG rows, 0 negative-xG rows, and covers 2025-12-05 through 2026-11-28. For the five target leagues, 1,670 rows are present, 1,667 have both xG values and 3 are missing. This snapshot is eligible only for kickoffs after its retrieval time; it is not evidence of historical prospective availability.
4. XG Mind team mapping QA records 62 automatic exact-normalized matches, 24 manual-review candidates, and 25 unmatched teams. Manual candidates must not be auto-accepted.
5. The separate 11footy source is documented as CC BY-NC 4.0. Keep it out of any commercial redistribution or production integration unless its non-commercial restrictions are explicitly acceptable and attribution is retained.
6. The latest inspected GitHub collector workflow collects Open-Matchday fixtures/results/goals and ESPN scoreboards/summaries. Its own collector doc explicitly excludes xG, confirmed lineups, injuries, odds, and player availability. An ESPN roster/summary section is not proof of a confirmed starting XI or injury list.
7. The workflow runs `create_prospective_locks.py` only if the canonical workbook exists at `data/2026_27_Futbol_Model_Merkezi_v11_ZAMAN_DUYARLI_TAKIM_GUCU.xlsx`. The repository README says that workbook is deliberately not copied to the public repository. Thus source snapshots can succeed while forecast lock creation is skipped.
8. The inspected `offline_model_engine.py` expects a `Mac_Duzeyi` sheet with columns `Lig, Tarih, Ev Sahibi, Deplasman, Ev Gol, Dep Gol, Ev xG, Dep xG`. It calculates Form and xG separately, then Harman50 only when both are available. Its last-five team features use all venues; the venue argument to `means` is currently unused. This is a known limitation to test, not a reason to silently claim home/away team-split features.
9. The existing prospective-lock utility is append-only and hash-verified. The current release gate remains HOLD until real, timestamped prospective locks and the required forward sample exist.

## Work order

### P0 — unblock reproducible forecasts without publishing the private workbook
- Choose a private input path for the canonical workbook (for example a private runner secret/artifact or a private repository). Do not commit the workbook or personal data to this public repository.
- Make the workflow fail visibly or publish an explicit `LOCKING_SKIPPED` status when the workbook is absent; never present a successful data-ingestion run as a successful forecast run.
- Add a preflight report containing workbook SHA-256, expected sheet/column checks, snapshot age, matched fixture count, and forecast lock count.

### P1 — close data coverage gaps
- Keep Open-Matchday and ESPN as independent fixture/status sources.
- Add a separately versioned, timestamped xG snapshot input using XG Mind CC BY 4.0 with attribution. Keep missing xG null and preserve source row IDs and checksums.
- Complete team mapping only through reviewed explicit mappings. Do not fuzzy-auto-map.
- Add confirmed XI only from a timestamped pre-kickoff source with a parser that verifies 11 unique players per side. Distinguish projected XI from confirmed XI.
- Keep injury/suspension, odds movement, referee/cards, shots/big chances, and rest/travel as separate fields with source, retrieval time, and confidence. If no free reliable source is available, mark NOT_AVAILABLE.

### P2 — improve and test the score engine
- Add explicit home/away team-history features as a challenger, not as a silent change to the baseline.
- Compare all-venue last-5, venue-split last-5, last-10, and recency-weighted variants using the same chronological folds.
- Keep Form, primary xG, XG Mind xG, and Harman as separate model arms; only test combinations after paired evaluation.
- Keep Dixon-Coles as a challenger because prior recorded testing did not beat the Poisson baseline.
- Evaluate exact-score NLL, Top-1/Top-3 exact-score hit rates, 1X2 log loss/Brier, team-goal MAE, and reliability by league and time window.
- Do not tune on the final holdout. No automatic promotion.

### P3 — operational proof
- Run unit tests and offline QA.
- Verify the private workbook is actually available to the runner without exposing it in repository history or logs.
- Generate the first real pre-kickoff immutable locks, then audit completed matches separately.
- Keep release status HOLD until at least 100 genuine prospective locks are accumulated and the predefined gates pass.

## Current decision

`HOLD`. The canonical workbook is available and verified in this audit session, but is not installed in the public GitHub runner. A stricter preflight now checks the expected SHA-256, 529 rows, required fields, null core values, duplicate fixture keys, and negative xG. A separate coverage diagnostic checks only records strictly before each fixture date and never backfills missing history. The current 22 November Bundesliga target teams each have 9 prior team-match rows (not 0); the 10th row is absent. The other target teams have at least 10 prior rows. These are historical workbook checks, not current-season completeness proof. Current fixture/feature feeds and genuine prospective locks remain the release blockers.


## Addendum — second audit pass (2026-12-11)

- Strict workbook preflight now requires the canonical SHA-256, exactly 529 data rows, all required fields, zero null core cells, zero duplicate fixture keys, and zero negative xG.
- Team-history diagnostic now reports strictly pre-fixture counts and last-five xG completeness. The four Bundesliga target teams in the 22 Nov fixture sheet each have 9 prior team-match rows; this is a one-match shortfall, not an absence of history.
- Prospective locks now require at least 10 prior matches for each team. The xG arm additionally requires both xG values on each team's last five prior matches. Tests verify that 10-match history can lock and 9-match history cannot.
- Offline Model QA passed 36 tests on the audit branch.
- One collection attempt fetched 15/15 Open-Matchday files and 75/75 ESPN scoreboard requests; fixture reconciliation reported 87 MATCHED records. The attempt's commit failed during rebase due audit/main workflow-file conflicts, so those snapshots were not retained. Daily collection is now restricted to main to prevent audit-branch data-commit attempts.
- No prospective locks were created. The canonical workbook remains absent from the GitHub runner; the workflow records explicit skip status.
- Release remains HOLD; no model arm promoted.


## Addendum — stale-history lock gate

- Added a maximum 14-day gap between each team's most recent recorded match and the fixture kickoff. A team with 10+ old matches is not considered forecast-ready; skipped records explicitly report `STALE_TEAM_HISTORY` and each team's history age.
- Reconciliation metadata must now reference the exact ESPN and Open-Matchday snapshot timestamps used to produce it. A fresh-looking reconciliation file built from different source snapshots is rejected.
- Added a regression test for stale team history. This is a conservative operational guard, not a claim that 14 days is an empirically optimal modelling window.


## Addendum — Form-only recent-results supplement

- Retrieved the five current Open-Matchday `results_2627.csv` source files directly. The files contain 128 completed match rows dated after the canonical workbook's last recorded match date (2026-11-21); latest dates by league range from 2026-12-06 to 2026-12-09.
- Added `supplemental_results.py` to ingest only checksum-verified, timestamped result CSVs, using the workbook's explicit Open-Matchday team crosswalk. Duplicate fixtures are skipped; a conflicting score against the canonical archive fails closed; unknown team aliases remain unmapped; future-dated rows are rejected.
- Supplemental rows contain goals only. Their xG fields remain null, so recent supplemental matches block the xG arm when they fall inside the last-five window. Form may use the updated goal history; Harman50 remains unavailable unless both Form and xG are available.
- The helper is wired into prospective lock creation and has isolated synthetic tests. It has not yet been run against a persisted current GitHub snapshot plus the private workbook; no actual locks are claimed.
- Offline QA on the audit branch passed 40/40 tests.


## Addendum — provenance and timestamp hardening (2026-12-11)

- The actual canonical workbook's Open-Matchday crosswalk was inspected locally. All source team names found in the five 2026/27 results CSVs have explicit league-scoped crosswalk entries; all mapped keys are represented in the canonical match archive. This is a mapping-coverage check, not a full row-by-row score reconciliation.
- Supplemental ingestion now rejects a manifest timestamp more than five minutes in the future, and fails closed if the workbook contains conflicting normalized Open-Matchday aliases for the same league/team.
- Forecast locks now reject future-dated source manifest timestamps (tolerance five minutes) as well as stale timestamps.
- Each lock now records SHA-256 provenance for the canonical workbook, Open-Matchday manifest, ESPN manifest, and reconciliation report, plus the supplemental manifest hash. This makes the exact data inputs auditable.
- Added synthetic regression tests for future manifests and conflicting source aliases. Real-source execution against the private workbook and persisted snapshots remains pending.


## Addendum — independent XG Mind source audit (2026-12-11)

- The current XG Mind repository was rechecked. Its latest data commit is 2026-12-10 20:30 UTC (`44b222504a25d5ae87edd895ca521be35d19ca4a`); README reports 25,523 xG fixtures across 108 competitions, CC BY 4.0, with a 30-day lag cutoff for open distribution.
- Current CSV inspection found 25,523 rows overall and 7,596 rows carrying one of the five target league labels. Those raw label counts are not a safe league filter: the 2026 rows labelled Bundesliga include Austrian clubs, and rows labelled Serie A include Brazilian clubs. League text alone is therefore insufficient to identify competition.
- In the five target labels, the CSV's latest match date is 2026-11-08; the 2026 season-year subset contains 863 rows before canonical team filtering. This is historical/lagged data, not a current pre-match feed for December fixtures.
- Added `xgmind_cross_source_audit.py` as a separate research-only comparison against the canonical workbook. It uses only exact normalized aliases that resolve uniquely inside the canonical league team set; foreign clubs under misleading league labels and ambiguous aliases are excluded. It compares xG only when fixture identity and full-time score match.
- The script reports source commit, retrieval timestamp, dataset hash, team/fixture mapping counts, score conflicts, and per-league xG absolute differences. It never replaces canonical xG or contributes to production forecast locks.
- The audit workflow runs only when the private canonical workbook is present; otherwise it writes an explicit skipped status. Offline QA passed 45/45 tests, including foreign-team contamination and score-conflict exclusions.
- Actual cross-source comparison metrics have not yet been produced because the private workbook is not present on the GitHub runner. The xG Mind source remains a historical independent-validation challenger, not a live/current xG input.


## Addendum — XG Mind competition-label contamination guard (2026-12-11)

- Inspection of the 2026-12-10 XG Mind archive found that its generic league labels are not safe as standalone competition identifiers. Examples include Austrian clubs appearing under "Bundesliga", Brazilian clubs under "Serie A", and Dynamo Kyiv under "Premier League".
- Added `xgmind_competition_filter.py`: a row is admitted only when both home and away clubs match the canonical roster for that league. It does not fuzzy-match, impute xG, or rewrite source values.
- Added `data/canonical_team_rosters_529.csv`, extracted from the verified 529-match workbook's five league-specific team-name history. This is a historical observed roster, not a claim that every listed club is in the current season.
- Added three regression tests covering same-label foreign teams, one-side roster mismatch, and unknown competitions. The QA workflow now runs these tests.
- Latest verified QA run: 48 tests passed (run 48857178889). The roster CSV is a source artifact and still requires a real-data filtering audit before xG rows are admitted to the modelling archive.
- XG Mind states the open archive has a 30-day lag; its latest data date in this inspection was 2026-11-08. Use as historical xG only, not as a current form or fixture feed.

- Added a manually triggered GitHub Actions workflow that fetches the XG Mind CSV from a pinned commit, applies the canonical 529-workbook league roster filter, and stores the filtered CSV plus SHA-256/QA report as a 30-day artifact. It has been added but not yet dispatched; no real-data filtered output is claimed.


## Addendum — measured XG Mind provider overlap (2026-12-11)

- Ran the pinned XG Mind competition filter on source commit `44b222504a25d5ae87edd895ca521be35d19ca4a`. It admitted 2,059 rows and rejected 23,464 rows against the canonical league roster; accepted rows had no missing xG.
- Compared the accepted rows with the private 529-match canonical workbook using league/date/home/away and full-time score. There were 219 exact score-matched overlaps and 0 score conflicts; 1,840 mapped rows had no corresponding canonical fixture key and were not counted as errors.
- Descriptive mean absolute provider differences on the 219 overlaps: home xG 0.2677, away xG 0.2197 overall. League-level figures are recorded in `XGMIND_CROSS_SOURCE_AUDIT_2026-12-11.md`.
- These values measure inter-provider disagreement, not xG model error or proof that either provider is superior. The XG Mind values remain a research-only comparison and do not replace the canonical xG series.
- Added a pinned-by-resolved-commit download to the cross-source audit script to avoid a race between fetching a moving `main` CSV and separately recording its commit.


## Addendum — XG Mind current-season quarantine and first real-data run (2026-12-11)

- The first actual XG Mind filter run (pinned source SHA-256 `7586f5e1cf70f32f760f464d64ae0644d1d16118e3dc9821a9b634cbbd2be874`) initially accepted 2,059 / 25,523 rows. This was rejected as a usable import because name variants caused false negatives and league labels were contaminated.
- Added 50+ explicit league-scoped XG Mind aliases; accepted rows increased to 4,418 across mixed seasons. This was still not a valid current-workbook join because the canonical 529-match workbook covers only the 2026 season.
- Tightened the filter to admit only `season_year=2026` for the current canonical roster. Latest real-data run accepted 500 rows and rejected 25,023; 19,027 rows were outside the 2026 season. Of the target-league-labelled 2026 rows, 500 were accepted and 363 failed the current-roster check.
- The 363 same-season exclusions were reviewed by league: 30 Bundesliga matches involved Austrian clubs (e.g. Sturm Graz / Red Bull Salzburg), one Premier League row involved Dynamo Kyiv / Karpaty, and the remaining 332 Serie A rows involved Brazilian clubs. These are source competition-label contamination, not name aliases to be added.
- Accepted current-season rows by target league: Premier League 100; La Liga 119; Bundesliga 81; Serie A 110; Ligue 1 90. Latest accepted xG match date in each league: 2026-11-08.
- Latest pinned-source audit run completed successfully and produced a 30-day artifact. The filter remains research-only: no XG Mind row has yet been joined to or substituted into the canonical workbook; exact fixture-key/score reconciliation and source-vs-canonical xG comparison are still required before any model use.
- QA now passes 51 tests, including explicit alias, league scoping, and previous-season exclusion tests.


## Addendum — daily result refresh and Form-arm readiness (2026-12-11)

- Inspected the immutable Open-Matchday daily snapshot retrieved at 2026-12-11T04:32:52.234928Z. All 15 expected files (fixtures/results/goals for five leagues) were fetched.
- The five result CSVs contain 128 completed-result rows dated after the canonical workbook's last match date (2026-11-21) and no later than the snapshot date: Premier League 33 (latest 2026-12-06), La Liga 28 (latest 2026-12-09), Bundesliga 20 (latest 2026-12-06), Serie A 26 (latest 2026-12-07), Ligue 1 21 (latest 2026-12-06).
- The audit-branch `supplemental_results.py` is designed to add these as Form-only history after validating the 12-hour manifest age, source-file SHA-256, explicit workbook team aliases, known team membership, duplicate fixtures, and score conflicts. Added rows retain null xG; they must never be used to fill or infer xG.
- Preliminary team-level coverage check for 15 reconciled fixtures scheduled on 2026-12-12: all 30 participating teams have at least 10 prior matches when the post-2026-11-21 result rows are included; each team's latest observed result is between 2026-12-04 and 2026-12-09. This is a readiness diagnostic, not a forecast lock; the exact supplemental loader still must run against the private workbook and pass all its validations.
- Consequence if the loader passes: the Form arm can become eligible for these fixtures under the 10-match / 14-day policy. The xG arm remains blocked wherever any of the last five team matches has null xG; Harman50 remains blocked unless both Form and xG arms are independently available. No forecasts were created from this diagnostic.
- ESPN independent snapshot retrieved at 2026-12-11T04:32:53.134342Z returned 87 events; reconciliation reported 87 MATCHED candidates. ESPN summaries retrieved at 2026-12-11T04:32:57.828914Z returned 44/44. All 44 had roster and odds sections, but 0/44 exposed a top-level injuries section. Section presence alone does not prove confirmed lineups or usable bookmaker prices.
- Operational blocker unchanged: the canonical workbook is not installed in the public GitHub runner. The main-branch daily workflow therefore skipped preflight, team-history coverage, cross-source xG comparison, and forecast locking. The audit branch must remain a draft until private-runner execution, source reconciliation, and immutable lock tests succeed.
- This addendum does not change the XG Mind audit conclusion: XG Mind remains a historical/research-only challenger; its current-season rows have not been imported into the canonical workbook.


## Addendum — live fixture history readiness audit implementation (2026-12-11)

- Added `audit_live_fixture_history.py` to evaluate reconciled upcoming fixtures against canonical history plus the checksum-verified, explicit-alias supplemental result loader. It reports per-team prior match counts, last prior match dates, history age, last-five xG completeness, and separate Form / xG / Harman50 readiness.
- The audit rejects stale/future/mismatched source snapshots, excludes same-day and future matches, and never converts supplemental null xG into a numeric value. It is a readiness audit only and does not create forecasts.
- Added five regression tests for minimum history, stale history, same-day exclusion, league isolation, and the expected Form-only state when recent supplemental rows have null xG.
- Integrated the readiness audit into the daily snapshot workflow after private workbook preflight and supplemental source collection. The workflow still runs only on main and skips private workbook operations when the workbook is absent.
- GitHub Actions QA run 48873950079 completed successfully: 56/56 tests passed, including the five new tests. This validates the code path with synthetic fixtures; it is not a claim that the private workbook has been run on the GitHub runner.
- The 128 recent result rows and 15-fixture readiness figures above remain preliminary source-level diagnostics until the private workbook is installed in a trusted runner and the real supplemental loader + live readiness report are executed end-to-end.


## Addendum — free multi-league API discovery and collector (2026-12-11)

- Identified Soccer Data API as the strongest currently documented free candidate for the missing 2026/27 inputs. Its Terms state new accounts start on Free; its Free plan is described as 50 requests/day, 10/minute, current season only, all stats endpoints and a five-minute live cache. The pricing page's rendered table was inconsistent during inspection (visible rows showed paid plans only), so the actual quota and endpoint permissions must be confirmed from the authenticated account's response headers before treating it as operational.
- Provider competition pages updated 2026-12-07 claim 2026/27 coverage of 100% for team stats, lineups and xG across all five target leagues. This is provider-reported coverage, not independently audited data yet.
- Documented endpoints cover match xG/non-penalty xG, big chances, total shots, shots on target, corners and cards; lineups distinguish predicted from confirmed via `confirmed`; team absences provide injury/suspension records; referee endpoint provides assigned referee and career card totals. Opening/closing bookmaker odds require Pro/Business and are not available on Free.
- Added `soccer_data_collector.py` with separate `stats` and `prematch` modes. It uses the five documented competition IDs, current-season IDs from the API, preserves raw JSON and SHA-256 locally, normalizes only provider-returned values, retains nulls, and enforces a 45-call local ceiling to leave a safety margin under the stated 50-call free allowance. The API key is read only from `SOCCER_DATA_KEY` and is never written to files.
- Added `test_soccer_data_collector.py` for missing-key fail-closed behavior, request-budget enforcement, stat-field mapping and null preservation. Latest QA run 48874449667 passed 60/60 tests.
- Raw Soccer Data responses are not committed or uploaded as public GitHub artifacts: the provider terms prohibit redistribution of the data as a dataset/feed. The collector is therefore not added to the public scheduled data workflow. It must run in a private/local environment with the key held as a secret.
- Added `FREE_SOURCE_REGISTER_2026-12-11.md` documenting source suitability, limits, licensing and the remaining gaps. Football API's complimentary key is a secondary Premier League-only cross-check (50 calls/day); StatsBomb Open Data is selected historical event data; XG Mind remains 30-day-lagged research data; Open-Matchday remains the fixture/result/statistics fallback with non-commercial/provider-rights caveats.
- No external API key was created or supplied in this session; no Soccer Data API request was made. No new xG, lineup, injury, referee or odds records have yet been imported into the canonical workbook. This is source discovery and collector implementation, not a completed data backfill.


## Addendum — user-directed open-source-only source pass (2026-12-12)

The previous turn's Soccer Data API recommendation did not meet the user's stricter requirement: it is a proprietary API with a free tier, not an open-source dataset. It is now explicitly excluded from the open-source source hierarchy and from the scheduled collection workflow. Its collector remains isolated code and is not to be used for this task.

Direct source inspection established:
- Open-Matchday 2026/27 CSVs provide results and a stats-covered subset. Actual files fetched on 2026-12-12:
  - PL 140 rows; 140 with non-null shots/SOT/corners/cards.
  - La Liga 152 rows; 151 with those fields.
  - Bundesliga 108 rows; 108 with those fields.
  - Serie A 140 rows; 140 with those fields.
  - Ligue 1 117 rows; 117 with those fields.
  These are the currently published CSV rows, not complete season fixture counts. Upstream README states shots/fouls/cards appear on about 19% of all result rows overall, no xG/lineups/injuries/odds, and non-commercial use only with attribution. No inference from source absence.
- OpenFootball 2026/27 public-domain/CC0 files fetched on 2026-12-12:
  - PL 380 fixtures / 45 completed
  - La Liga 380 / 64
  - Bundesliga 306 / 33
  - Serie A 380 / 50
  - Ligue 1 306 / 41
- Added `openfootball_collector.py` and `test_openfootball_collector.py`; collector stores timestamped raw JSON and SHA-256 and explicitly never overwrites canonical history. Added to the daily workflow.
- StatsBomb Open Data has event streams and lineups for selected competitions, but is not complete for the current five-league season. Use only for historical/selected-match research with attribution.
- 11footy includes 115k matches, shot xG, lineups and event data but is CC BY-NC 4.0. It remains excluded from commercial/production use; only private non-commercial research could be considered after full audit.
- Understat and visible stats websites are not accepted as open-source data feeds merely because pages are publicly viewable; no scraper is approved without rights/terms confirmation.
- No complete, verified, openly licensed current-season source was found for match-level injuries, official confirmed XIs, referee assignments, or opening/closing odds. These remain missing until evidence exists.
- No match-level data was added to the canonical workbook in this pass. Source collection and availability measurement are distinct from validated model ingestion.
