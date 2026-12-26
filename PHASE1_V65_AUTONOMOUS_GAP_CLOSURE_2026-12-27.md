# V65 autonomous gap-closure checkpoint — 2026-12-27 (Europe/Istanbul)

## Decision

**Phase 1 remains HOLD. Phase 2 remains closed.** This checkpoint records implementation and verified evidence; it does not claim the release gates are complete.

## Repository safety

- Repository: `ufukblt/Futbol`
- Base branch: `main`, base commit `b7a2351b227a99da013d9ced08d7b7c2583e12fd`
- Working branch: `v65/autonomous-gap-closure-20261227`
- Draft PR: https://github.com/ufukblt/Futbol/pull/64
- Existing independent benchmark PR #62 was not changed.
- No writes were made to the canonical 529-match workbook, Supabase records, forecast locks, PitchAPI payload history, model coefficients, or main branch.

## 1. Implemented: canonical team identity foundation

Added:
- `team_identity_registry.py`: strict league/source-scoped alias resolution; global team IDs are separate from league IDs; season membership is a separate relation; no fuzzy matching; missing/ambiguous records fail closed; same-team home/away fixtures are rejected.
- `data/team_identity/league_registry.csv`: five stable league IDs.
- `data/team_identity/team_registry.csv`, `team_aliases.csv`, `team_membership.csv`: 96 official 2026/27 team records, 96 source-scoped official aliases and 96 season memberships across the five leagues.
- `data/team_identity/SHA256SUMS.txt`: SHA-256 manifest for the three ledgers. The CSV `observed_at_utc` values are UTC; the capture time is reported as 2026-12-27 02:14:50 Europe/Istanbul.
- `test_team_identity_registry.py`: fourteen isolated tests.
- Updated the existing Python regression workflow to include the new test file.

Validation: an isolated local test harness covering the fourteen committed test cases and the 96-row seed data passed 14/14. The tests cover five-league counts, same-name cross-league isolation, validity windows, timezone-aware provenance timestamps, duplicate/ambiguous aliases and multi-season identity continuity. GitHub Actions run #2084 executed the existing provider collector regression test step, including `test_team_identity_registry.py`, with **success**. The overall workflow remains `in_progress` in the historical OpenFootball multi-season collection/validation steps; final workflow conclusion is pending.

Important limitation: 96 current-season clubs and memberships are sourced from official league pages, but prior-season promotion/relegation history is not yet populated. Provider-specific aliases (ESPN, OpenLigaDB, PitchAPI, XGMind and 11footy) are not inferred from display-name similarity and still require separate source-feed evidence. This is a verified 2026/27 baseline, not yet a complete historical identity system.

## 2. Bundesliga historical reconciliation

Latest repository evidence: `PHASE1_VERIFICATION_UPDATE_V171_2026-12-26.md`.
- OpenLigaDB finished rows: 126.
- Exact ESPN date/home/away/score cross-check: 126/126.
- Unresolved fixtures: 0; score conflicts: 0.
- 38 results absent from the canonical workbook were appended only to a temporary QA copy; added xG fields remain NULL.
- Three date-cluster windows: 43 / 39 / 44, without splitting same-day matches.
- Canonical workbook modified: false.

This closes the recorded 2026/27 Bundesliga result reconciliation gap for that 126-match cohort. It does not certify every historical season or establish a global canonical team registry.

## 3. PitchAPI integrity

Latest repository evidence: V171 and the source-rights registry.
- 447 unique match records.
- 26 revised match IDs; latest revisions passed 26/26 exact-hash shot checks.
- 713 shot rows checked across those selected revisions; team shot counts and xG sums matched.
- 60-day run: 357 fixtures observed, 350 accepted, 7 rejected because shot payload periods were null.
- 10,138 unique shots in the accepted 60-day cohort; 775/775 raw payload hashes verified.
- Six old forecast locks remain quarantined. They were not reactivated.
- PitchAPI use remains internal research only pending written betting-integration and upstream competition-data rights clarification.

The seven null-period matches remain excluded; no missing shots or xG were imputed.

## 4. XGMind, 11footy and OpenPlay separation

- XGMind: 7,684 source rows; 917 foreign-competition rows quarantined; 6,767 candidate-clean rows. The 2026-12-26 source snapshot SHA-256 is recorded as `d268030ebc10052e53eb3ea5ea970e78c35081df7437635df6b011610acf9734`. Source provenance/upstream rights and record-level captured-at timestamps remain unresolved; candidate-clean is not production-approved.
- 11footy: CC BY-NC 4.0; non-commercial research only. No commercial training or redistribution permission is assumed. It remains isolated from XGMind.
- Football Charts Free API: the main-branch rights register records explicit permission for private personal-project storage, pre-kickoff snapshots and private model training, with 200 requests/day after email verification. It covers all five leagues but provides no xG, odds, lineup or injury fields; raw-data redistribution and commercial/public app use remain prohibited. A separate Form-only ingest pipeline, OIDC-protected Supabase Edge Function and append-only snapshot table already exist on main. No payload has been ingested because the user-owned `FOOTBALL_CHARTS_API_KEY` GitHub Actions secret is not present/available to this run. This is currently the strongest no-cost Form-only route for the 100-lock effort, subject to live payload/hash/fixture tests; it does not solve xG/Harman.
- OpenPlay: official repository states CC BY 4.0 and documents shot-level xG for the five leagues through 2025/26, not 2026/27. Its README says the data was collected from public WhoScored pages showing the Opta/Stats Perform feed; the maintainer states no affiliation/endorsement. The release documentation advertises `checksums.json` and `SHA256SUMS.txt`, but the actual release asset has not been downloaded and independently hash-verified in this checkpoint. Upstream rights remain UNVERIFIED; do not ingest to production.

## 5. Lineup and injury coverage

The repository's 2026-12-26 source-rights register records:
- PitchAPI lineup snapshots: 403.
- 53 unique matches; 397 predicted snapshots and 6 confirmed-both snapshots.
- The six confirmed-both observations cover La Liga, Premier League and Serie A; no confirmed Bundesliga or Ligue 1 coverage was recorded.
- No structured injury table/feed was recorded.
- Squad absence/availability signals are not to be relabelled as confirmed injuries.

Source alternatives checked in the main-branch rights register:
- Highlightly: official documentation lists all five leagues and confirmed-XI timing, but its Terms §7.1.6 prohibit betting/gambling use; excluded unless an explicit written waiver is obtained.
- LeagueSpy: five-league probable-XI coverage is listed, but plans are paid/on request and model-training, betting and storage rights are not cleared; not a free dependency.
- API-Football Free: its reviewed free tier lacks 2026/27 coverage (documented seasons 2022–2024); excluded for the current season.
- ESPN: endpoint coverage is useful for independent cross-checks, but public-endpoint/upstream rights are UNVERIFIED; no production features or lock creation.
- PitchAPI: current partial coverage only; internal research pending betting-use clarification and no structured injury feed.

The five-league confirmed-lineup and injury acceptance gate remains open.

## 6. Prospective locks

Latest V176 audit:
- 390 Form-v1 locks: technically pre-kickoff with valid hashes, but excluded because source rights/provenance are unresolved.
- 39 Form-v2 locks: rights-cleared Form-only, but only four leagues (no Ligue 1); no StrikerAPI calls are being resumed due the prior cost/credit constraint.
- 50 PitchAPI full-model locks: rights-excluded; six remain quarantined.
- Rights-cleared full Form+xG+Harman locks: 0.
- Rights-cleared lock cohort covering all five leagues: 0.

The 100-lock gate is **NOT MET**. Duplicate submissions, historical locks, predicted lineups and rights-unverified records do not count. No synthetic or backdated locks were created.

## 7. Walk-forward and external benchmark

- OpenFootball 2025/26 CC0 historical results support a separate Form-only prior QA; they are not current-season xG or pre-match snapshots.
- V171 reports static 2025/26 XGMind prior-only QA with three chronological windows meeting minimum counts for the isolated Form, xG and Harman research tracks. The rolling 30-day XGMind variant still fails first-window xG/Harman coverage and its publication delay is not record-level point-in-time evidence.
- The Open Model remains an isolated external 1X2/exact-score benchmark under PR #62. Its benchmark results are not internal model performance and are not merged with the 529-match archive or internal feature tracks.
- A complete same-match-set, five-league, three-window comparison of Form, xG, Harman and calibrated Poisson with all requested metrics and bootstrap intervals is not evidenced as complete in this checkpoint.

## 8. Current blockers

1. Add and validate provider-specific aliases and prior-season promotion/relegation memberships from each provider's own feed and official season evidence; retain unresolved names as UNVERIFIED.
2. Independently audit the six quarantined historical PitchAPI locks; do not reactivate automatically.
3. Obtain written PitchAPI betting-integration and upstream data-rights clarification.
4. Establish XGMind upstream provenance and record-level capture-time evidence, or keep it excluded from production.
5. Download OpenPlay's official release asset, verify each advertised SHA-256, inspect row-level issues and settle upstream WhoScored/Opta rights before any ingestion.
6. Build five-league confirmed-lineup and independent injury/availability coverage with published/observed timestamps and source rights.
7. Add the user-owned free Football Charts API key as GitHub Actions secret `FOOTBALL_CHARTS_API_KEY`, then run its existing `workflow_dispatch` or wait for the 09:25 Istanbul scheduled run; verify all five payloads, hashes and snapshot timestamps before counting any subsequent prospective locks. Football-Data.org remains conditional because its terms do not expressly settle model-training/betting use.
8. Accumulate at least 100 new genuine rights-cleared prospective locks, with at least 20 per league, using permitted source snapshots and immutable hashes.
9. Complete full walk-forward comparison and independent per-league metrics/intervals without changing model coefficients.
10. Obtain a successful GitHub Actions execution for the new team-identity test and confirm the workflow regression suite passes.

## Final status

**PHASE 1: HOLD — NOT COMPLETE.** The team-identity code foundation and the existing Bundesliga/PitchAPI verification repairs are recorded. Team roster population, full rights clearance, confirmed lineups/injuries, 100 eligible prospective locks, full model comparison and final CI evidence remain outstanding. No Phase 2 transition is authorized.
