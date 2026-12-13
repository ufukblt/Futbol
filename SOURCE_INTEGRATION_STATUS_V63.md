# V63 — Prospective forecast lock readiness gates

Date: 2026-12-13

## Scope

This is a feature branch based on the current main repository. It does not modify the canonical 529-match workbook, model weights, existing forecasts or production release decision.

## Changes

- All three source artifacts (Open-Matchday, ESPN and fixture reconciliation) must have timestamps.
- Source snapshots must be no more than 12 hours old; timestamps more than five minutes in the future are rejected.
- Reconciliation metadata must identify the exact ESPN and Open-Matchday snapshot timestamps used to build it.
- The lock payload now records SHA-256 references for the canonical workbook and all three source artifacts.
- Both teams must have at least 10 strictly pre-fixture matches in the same league.
- Each team's latest prior match must be no more than 14 days before kickoff.
- The xG model arm is eligible only when both xG values are present in each team's last five prior matches.
- Form, xG and Harman50 remain separate. Unavailable arms remain null; Harman50 is created only when both Form and xG are available.
- Skipped fixtures report prior-match counts, history age and the reason for rejection.
- The scheduled snapshot workflow is restricted to main; feature branches do not publish source snapshots or try to rebase data commits.

## Validation

- GitHub Actions Offline Model QA run: https://github.com/ufukblt/Futbol/actions/runs/49037499286 — SUCCESS, 50 tests passed.
- GitHub Actions Python regression run: https://github.com/ufukblt/Futbol/actions/runs/49037954987 — SUCCESS, 88 tests passed, including the OpenFootball score-shape parser tests.
- New checks include 10-match minimum, stale-history rejection, same-day/other-league exclusion, reconciliation/source timestamp mismatch rejection, and safe handling of malformed OpenFootball score shapes.

## Live data run

A feature-branch snapshot attempt completed all collection and normalization steps:

- Open-Matchday collection: SUCCESS.
- ESPN scoreboard collection: SUCCESS.
- ESPN summaries: SUCCESS.
- Fixture reconciliation: SUCCESS.
- Normalized source adapter: SUCCESS.
- Source quality report: SUCCESS.
- Existing-lock audit: SUCCESS.
- Forecast lock step: executed, but no private canonical workbook is available in the public runner, so no genuine lock was created.
- Final snapshot commit: FAILED during rebase because the feature branch and main had conflicting create_prospective_locks.py histories. No claim is made that the new snapshot was persisted.

The scheduled workflow is now guarded to run only on main, avoiding repeated data commits from this feature branch.


## Model parity and release boundary

The repository's current `offline_model_engine.py` is an all-venue last-five Form / xG / Harman50 research engine. Its `means(..., venue, ...)` function does not apply a venue filter; the venue argument is currently unused. It is therefore not the same as the canonical V26 workbook's calibrated team-strength Poisson candidate or the workbook's venue-aware xG candidate. The V26 workbook reports a 303-match historical sample and a 91-match chronological control set; its exact-score calibration experiment worsened score log loss and was not adopted.

V63 does not pretend these implementations are equivalent. Any lock emitted by this repository engine is explicitly tagged `repository-core-v1-research-only`, carries SHA-256 hashes of the model and lock-pipeline code, and records `model_parity_to_v26_workbook=NOT_VERIFIED` plus `production_release_status=HOLD_RESEARCH_ONLY`. These locks may support a separate prospective research track, but they do not validate or replace the V26 workbook model. Model weights and the canonical workbook remain unchanged.

## Additional independent fixture source — OpenFootball (CC0)

A separate OpenFootball collector and five-league registry were added to the feature branch. The upstream football.json repository declares its data/schema/scripts public domain and CC0 1.0; its latest-season mirror is refreshed daily, but the upstream Football.TXT inputs are not themselves guaranteed to update daily.

Live file inspection of the 2026/27 JSON endpoints found:
- Premier League: 380 fixtures, 45 completed scores.
- La Liga: 380 fixtures, 64 completed scores.
- Bundesliga: 306 fixtures, 33 completed scores.
- Serie A: 380 fixtures, 50 completed scores.
- Ligue 1: 306 fixtures, 41 completed scores.
- Total: 1,752 fixtures, 233 rows with a valid full-time score.

This completed-result volume is too low to treat OpenFootball as the current results source for the whole season. It is an additional independent cross-check only. It has not yet been joined to Open-Matchday/ESPN in the canonical reconciliation table, and exact team/date/score matching plus an ambiguity-safe alias registry remain required.

### OpenFootball upstream freshness result — critical
The five 2026/27 league files all resolve to the same latest upstream commit:
- Commit: e6744429ee395bc86f247348c6184bb08d4eb361
- Commit time: 2026-09-22 09:33:49 UTC.
- At this audit date (2026-12-13), the source content is more than 80 days old.

The repository README describes a daily build, but the individual 2026/27 JSON files themselves have not changed since 22 September. A fresh HTTP retrieval timestamp must not be mistaken for fresh source data. The V63 collector now queries GitHub's latest commit metadata for each league file, records source commit SHA/time and source age, and marks sources older than 72 hours STALE/ineligible. The daily OpenFootball collector is therefore an audit capture only unless upstream file commits become fresh.

### Preliminary OpenFootball ↔ Open-Matchday result comparison

The five OpenFootball JSON files and five Open-Matchday results CSVs were fetched directly and compared by league, match date and conservative team-name normalization. This is a diagnostic comparison, not an accepted reconciliation:
- Open-Matchday completed results: 661 total (PL 140, La Liga 153, Bundesliga 109, Serie A 141, Ligue 1 118).
- OpenFootball completed results: 233 total (PL 45, La Liga 64, Bundesliga 33, Serie A 50, Ligue 1 41).
- Candidate pairs after exact normalized names plus limited generic suffix handling: PL 9, La Liga 23, Bundesliga 29, Serie A 0, Ligue 1 19 (80 total).
- All 80 candidate pairs had identical full-time scores, but the generic suffix pass is not an approved alias registry and may be ambiguous. The remaining 153 OpenFootball results were not matched.
- Therefore OpenFootball is not yet a verified 3rd source for all five leagues. Build and manually review a per-league alias registry, enforce one-to-one team identity, and then reconcile date + home + away + score before promoting any pair to VERIFIED.

A schema issue was found during live inspection: some rows use `score: [0,0]` rather than `score.ft: [home,away]`. The collector now accepts only a validated non-negative integer pair under `score.ft`; other shapes remain UNKNOWN and do not cause a whole-league collector failure. Regression tests were added. The live scheduled collector is restricted to main and will only run after the draft PR is merged.

## Source audit update — 2026-12-13

### Verified current-season free feed
The latest persisted main-branch normalized snapshot inspected for this audit was retrieved at 2026-12-12 22:05 UTC:
- 1,752 fixtures across the five leagues.
- 11,126 observations.
- 0 orphan observations and 0 invalid/missing observation timestamps.
- ESPN reconciliation: 90/90 reconciliation-eligible fixtures matched. The remaining 1,662 fixtures were outside the ESPN reconciliation window, not unmatched.
- Completed-match shots, shots-on-target, corners, fouls and cards are present at approximately 98.69%–100% coverage by league.
- This is Open-Matchday match statistics, not xG. Open-Matchday is informational/non-commercial with attribution; underlying provider rights remain applicable. It is not a commercial data feed.

### Best candidate for private model inputs: StrikerAPI
Current official docs show:
- 500 free credits per month.
- get_lineups: 5 credits; announced starting XI, formation and bench are read before kickoff once the club publishes the team sheet, usually about one hour before.
- get_availability: 5 credits for a club; its absent status means missing from at least two recent matchday squads. It is not a medical injury diagnosis and must not be mapped to injured.
- get_events: 10 credits; shot events include xg_point_in_time, intended for historical backtests using earlier-season model fitting. Current/revalued xg is not point-in-time.
- get_odds: 5 credits per match or 10 credits per day; line movement: 10 credits per match. Opening and closing captures are pre-kickoff only.
- The 500-credit allowance is insufficient for full all-fixture, all-endpoint coverage. Use a transparent sampling budget; no data is inferred for unqueried matches.
- Terms permit storing/deriving data and using it for research/model training, but prohibit redistributing raw or bulk odds/feed data. Keep provider-derived values private and do not publish them in this public repository.

### PitchAPI decision
The current PitchAPI terms page (updated 29 Nov 2026) broadly permits internal tools, research and redistribution, but its product documentation explicitly says it is not a licensed feed for betting integration. Because those statements conflict for this project's intended use, PitchAPI remains excluded from the betting-oriented model input path until the provider clarifies the permitted purpose in writing. It may be evaluated separately for non-betting research if terms and provider rights are confirmed.

### Official referee information sources
Official referee information pages were located for all five leagues, but per-match appointment coverage is not yet validated end-to-end:
- Premier League: official matchweek appointment articles exist.
- La Liga: RFEF Comité Técnico de Árbitros publishes current-season matchday designation pages and PDFs.
- Bundesliga: the official DFB referee appointments page exists; its current match-specific content was not extractable in this crawl.
- Serie A: Lega Serie A publishes matchday designation notices.
- Ligue 1: the official Ligue 1 site publishes the 2026/27 referee roster; a current-season per-match appointment feed has not yet been confirmed.

Treat referee identity as UNKNOWN until a timestamped appointment is joined to the exact fixture. These sources do not by themselves provide historical referee card averages. Historical referee-match identity still needs to be collected and joined to match card totals; no referee feature is active in the model yet.

### Still unavailable in the normalized layer
- PitchAPI xG / shots / big chances: 0 observed records.
- StrikerAPI xG / odds / odds movement / lineups / availability: 0 observed records.
- Manual confirmed/probable lineup, injury and suspension evidence: 0 observed records.
- Big chances: 0 observed records from current normalized feeds.
- No real API credentials were used in this audit.

## Next external prerequisite — private StrikerAPI probe

The public repository already contains a manually triggered workflow named **Private StrikerAPI weekly probe**. It reads only the GitHub Actions secret `STRIKERAPI_API_KEY`, accepts a 1–14 day window and a hard 11–125 credit ceiling, emits a sanitized coverage summary, and deletes all raw/derived provider files from the runner.

To run it:
1. Repository Settings → Secrets and variables → Actions → New repository secret.
2. Name: `STRIKERAPI_API_KEY`. Never paste the key into chat, source code, CSV or issue comments.
3. GitHub Actions → Private StrikerAPI weekly probe → Run workflow.
4. Initial safe probe: days=7, max_credits=110.

This workflow verifies live endpoint availability and coverage but deliberately does not persist model inputs. For actual PIT xG inputs, use `strikerapi_pit_game_crosswalk.py` and `strikerapi_pit_xg_collector.py` in a private/local environment. One target fixture per league can require up to 410 credits (10 for five league crosswalks + 400 for up to 40 historical match event calls), within the provider's 500-credit monthly free allowance. Exact selected counts may be lower; never fill gaps by inference.

PitchAPI is not requested for this betting-oriented workflow pending written clarification of its product-page betting-feed restriction.

## Current release decision

**HOLD / RESEARCH ONLY.**

No live provider xG, confirmed lineups, injuries/suspensions or bookmaker odds were observed in the normalized layer. StrikerAPI and PitchAPI keys are not available to this run. The private canonical workbook is not installed in the public GitHub runner. No genuine prospective forecast locks were created.

The 50 passing tests prove local/mock logic only. They do not prove live API coverage, model accuracy or betting profitability.
