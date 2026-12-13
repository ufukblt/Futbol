# Futbol Model — keyless data collection (V1)

This repository provides a keyless daily collection layer for the five major European leagues.

## Collects
- 2026/27 fixtures, completed-results and goal-event CSVs for Premier League, La Liga, Bundesliga, Serie A and Ligue 1.
- UTC retrieval timestamp, source URL, row count, columns, byte count and SHA-256 for each fetched file.
- A separate XG Mind public archive collector (CC BY 4.0) for lagged historical team-match xG, with exact-alias point-in-time priors and a 45-day per-team age gate.
- Immutable dated snapshot folders plus `data_snapshots/latest.json`. Goal-event files provide match date, teams, goal minute, running score (when supplied) and scorer (when supplied).

## Does not collect
Live/current-match xG, shot-level xG, confirmed lineups, injuries/suspensions, bookmaker odds or player availability. The XG Mind archive has a documented 30-day distribution lag; it is a historical prior source, not a current match feed. It does not estimate missing values or modify historical forecasts/results.

## Lagged xG archive (V64)
- Source: XG Mind public CSV archive, CC BY 4.0, with attribution to XG Mind.
- Run: `python collect_xgmind_archive.py --out xgmind_snapshots`; optionally add `--fixtures normalized_data_v64/normalized_fixtures.csv` to build point-in-time team priors.
- Immediate bootstrap: the preserved 2026-12-04 XG Mind snapshot contains last-10 xG-for/xG-against priors for all 96 current five-league teams in `data/xgmind/bootstrap_team_state_2026-12-04.csv`; provenance and SHA-256 are in the adjacent manifest. Build fixture priors with `python build_xgmind_bootstrap_priors.py --fixtures normalized_data_v64/normalized_fixtures.csv --out xgmind_bootstrap_priors`.
- The collectors filter by league and country, store source SHA-256/retrieval timestamps, preserve missing xG, resolve only exact aliases already in the V64 registry, exclude fixtures already started at the actual input cutoff, and return HOLD if a source snapshot is unavailable at cutoff or the latest team xG observation is more than 45 days old.
- The public archive documents a 30-day lag. It does not close current xG freshness for matches in that lag window.
- The existing 529-match xGTables/Sportmonks values remain a separate legacy user archive. xGTables explicitly prohibits automated collection of its 2026/27 data; no refresh/scrape is performed. Provider xG values are never averaged.
- Tests: `python -m unittest -v test_collect_xgmind_archive.py`.
- XG-only draft scoring: `python score_xgmind_priors.py --priors xgmind_bootstrap_priors/prior_features.csv --source-manifest data/xgmind/bootstrap_team_state_2026-12-04.manifest.json --out xgmind_bootstrap_priors`. It emits a separate score distribution only for fixtures strictly after the current input cutoff; forecasts are draft/unlocked and are not blended with Form, Harman50 or V26.
- The offline model engine accepts exactly one xG source at a time: `--xgmind-bootstrap` for the 4 Dec snapshot or `--xgmind-live-priors` plus `--xgmind-live-manifest` for the lagged archive. It rejects provider blending.

## Automation
The separate source-collection workflow is scheduled every six hours (05:25, 11:25, 17:25 and 23:25 UTC). A feature-branch live probe succeeded on 13 Dec: 137 bootstrap xG-only forecasts and 61 lagged-archive xG-only forecasts passed point-in-time QA. Sustained scheduled reliability and refresh before the 45-day bootstrap gate expires still require monitoring. The offline QA workflow runs independently on model-code changes. No API key or secret is required.

## Source and restrictions
Source: [open-matchday](https://github.com/oladeeayo/open-matchday), 2026/27 CSV files. Upstream states informational/non-commercial use with attribution; provider rights may also apply. Review upstream DISCLAIMER.md before wider reuse.

## Integrity
Blank means unavailable, never zero. Every downloaded source file is retained with SHA-256 and retrieval time. Failed downloads are recorded as UNAVAILABLE. This layer is separate from the canonical 529-match workbook and never overwrites it.

## Independent ESPN mirror (V1)
- `collect_espn_scoreboard.py` fetches scoreboard JSON for the same five leagues for today through the next 14 calendar days (75 requests per daily run).
- Raw JSON is retained per retrieval timestamp; event index stores only source-provided event ID, kickoff, status, team names/IDs and scores.
- This is a second fixture/status source, not a confirmed lineup, injury, odds or xG feed.
- `test_espn_collector.py` tests league mapping, date-window size and conservative event normalization.
- GitHub Actions now runs both collectors daily; it still requires the workflow to execute successfully before live coverage is considered operational.
- ESPN endpoint reference: `https://site.api.espn.com/apis/site/v2/sports/soccer/{league}/scoreboard?dates=YYYYMMDD`; league slugs: eng.1, esp.1, ger.1, ita.1, fra.1.

## Event-level ESPN summary audit (V1)\n- `collect_espn_summaries.py` fetches ESPN event summaries for scoreboard events within 72 hours of kickoff.\n- Raw JSON, SHA-256 and source-section presence are recorded. The script does not assume that a roster or summary section means a confirmed starting XI.\n- `test_espn_summaries.py` checks the collection horizon.\n- Summary endpoint pattern: `https://site.api.espn.com/apis/site/v2/sports/soccer/{league}/summary?event={id}`. ESPN summary and injury endpoints are documented by community-maintained API references; actual league/event field availability must be verified from each response.\n\n## Offline modeling and audit\nSee [README_OFFLINE_MODEL.md](README_OFFLINE_MODEL.md), [FORECAST_LOCKING.md](FORECAST_LOCKING.md), and `forecast_lock_schema.json`. Form, xG and Harman50 are calculated separately; all retrospective forecasts use strictly earlier dates. Pre-match locks are append-only and post-match audits are separate files. The offline engine is research-only and cannot promote itself to production.\n\n## Cross-source fixture reconciliation (V1)
- `reconcile_fixtures.py` compares Open-Matchday upcoming fixtures with ESPN events in the same 15-day window.
- Team names are normalized for case, accents and punctuation, then matched using an explicit league-scoped source alias crosswalk. No fuzzy or guessed aliases are auto-accepted.
- A unique home/away pair within +/-1 calendar day is marked MATCHED; multiple candidates are AMBIGUOUS; other rows remain unmatched.
- Latest verified run (2026-12-09 16:21 UTC): 88/88 fixtures matched across the five leagues after applying the explicit crosswalk.
- Open-Matchday kickoff time is documented as fixed UTC+1 (CET-1 convention); the report records the computed minute difference against ESPN UTC for review.
- The report never changes source data or forecasts. It is a QA report, not an automatic correction layer.
- Workflow runs the reconciliation after both source collectors and commits reports under `reconciliation_reports/`.
- The same workflow checks completed ESPN events against immutable forecast locks and writes separate post-match audits.
- Prospective lock creation is implemented but will be skipped until the canonical workbook is installed in the runner's `data/` directory. It has deliberately not been copied to the repository because the xG provider's redistribution rights have not been cleared. No forecast is locked while this prerequisite is absent.


## PitchAPI raw source collector (V43)
- `pitchapi_collector.py` collects raw daily match payloads for a requested UTC date range: match detail, shots/xG, lineups, match stats, events, player stats and advanced analytics.
- Each response is retained as a raw JSON file with SHA-256, UTC retrieval time, HTTP status and quota headers in `manifest.json`.
- A predicted lineup is preserved as predicted using the provider's `confirmed` and `lineup_type` fields; it is never relabelled as confirmed.
- HTTP 404/analytics-unavailable responses are recorded as unavailable; 429 stops the run to protect the daily quota. Missing values are not converted to zero.
- Run: `python pitchapi_collector.py --from YYYY-MM-DD --to YYYY-MM-DD --out pitchapi_snapshots`.
- Set `PITCHAPI_API_KEY` in the environment or GitHub Actions Secrets. Never commit or paste the key into source code.
- Tests: `python -m unittest -v test_pitchapi_collector.py`.
- Status: collector and mocked tests are committed; live five-league coverage remains UNVERIFIED until the secret is configured and representative responses are captured. This collector is raw ingestion only and does not yet merge PitchAPI fields into the canonical workbook or any forecast.


## Source ingestion expansion (V44)
- `strikerapi_collector.py` supports a date-wide odds snapshot (10 credits per UTC date) and a CSV-driven match sampler for odds (5), lineups (5), line movement (10) and team availability (5) calls, with a hard per-run credit ceiling.
- StrikerAPI league slugs: `laliga`, `bundesliga`, `seriea`, `ligue1`; Premier League uses its documented league identifier from the provider's list. Keep source game IDs separate from PitchAPI match IDs.
- StrikerAPI `get_availability` is not an injury feed: its own docs state that `absent` means missing from recent matchday squads and may mean injured, suspended, ill or dropped. It must never be mapped to injured. `likely_suspended` is a red-card-based signal; yellow-card bans are not modelled.
- `validate_availability_evidence.py` validates manually sourced injury/availability CSV records. Each row requires league/team/player/status, source URL and timezone-aware observation timestamp. Squad absence cannot be given a medical diagnosis by inference.
- `audit_source_snapshots.py` verifies raw payload SHA-256, missing files, observed nulls and snapshot age. Its report explicitly does not treat absent keys as zero or as schema completeness.
- Run tests: `python -m unittest -v test_pitchapi_collector.py test_strikerapi_collector.py test_audit_source_snapshots.py test_validate_availability_evidence.py`.
- No scheduled live raw-data workflow is enabled yet: this repository is public, and provider terms/storage permissions must be settled before raw feeds are persisted as artifacts or committed. The collector is ready for controlled execution once a private storage destination is available.
- StrikerAPI's 500-credit monthly free allowance makes date-wide odds snapshots (10 credits/day) more sustainable than repeated per-match movement calls. Match-level movement is 10 credits per call and must be sampled within a strict budget.
- Live API ingestion remains unverified until secrets are configured and the workflows return real responses for all five leagues.


## V44 integration ledger
See [SOURCE_INTEGRATION_STATUS_V44.md](SOURCE_INTEGRATION_STATUS_V44.md) for the exact current state, provider semantics, repository storage boundary, CI status and remaining acceptance gates. Referee data is excluded. Live provider ingestion and test execution are not marked complete until verified.


## V45 source integration update
See [SOURCE_INTEGRATION_STATUS_V45.md](SOURCE_INTEGRATION_STATUS_V45.md) for the low-credit StrikerAPI schedule ID crosswalk, exact-only matching rules, PitchAPI provider error classification and current validation gates.


## V46 normalized source quality reporting
See [SOURCE_INTEGRATION_STATUS_V46.md](SOURCE_INTEGRATION_STATUS_V46.md). `build_source_quality_report.py` creates league × source × field coverage/freshness reports from normalized fixture and observation CSVs. It flags missing, stale, duplicate and orphan observations without imputing values or altering forecasts. The adapters from current raw source snapshots into this normalized schema are the next integration step.


## V47 live normalized integration
The daily workflow now creates normalized five-league fixture/observation tables and a field-level quality report under `normalized_data/`. See [SOURCE_INTEGRATION_STATUS_V47.md](SOURCE_INTEGRATION_STATUS_V47.md) for actual coverage, CI runs, exact ESPN reconciliation scope, remaining PitchAPI/StrikerAPI/manual-evidence gaps and model HOLD status.


## V48 source connection runbook and acceptance gates
See [SOURCE_CONNECTION_RUNBOOK.md](SOURCE_CONNECTION_RUNBOOK.md) for secure provider-key setup, local collectors, manual evidence templates and storage/licensing rules. [SOURCE_INTEGRATION_STATUS_V48.md](SOURCE_INTEGRATION_STATUS_V48.md) records what is verified and what still requires external credentials, source evidence or prospective validation. Templates: [manual lineup evidence](templates/manual_lineup_evidence.csv) and [manual availability evidence](templates/manual_availability_evidence.csv).


## V50 selected providers and private probe
See [SOURCE_INTEGRATION_STATUS_V50.md](SOURCE_INTEGRATION_STATUS_V50.md). PitchAPI is selected as the primary free xG/lineup candidate; StrikerAPI remains the low-credit odds candidate; OpenFootAPI free is only a fixture/standings fallback (xG/lineups require Developer); Football Charts is an optional benchmark. The manual [private provider probe](.github/workflows/private-provider-probe.yml) writes raw PitchAPI responses only to ephemeral runner storage and publishes a sanitized summary. Add `PITCHAPI_API_KEY` under GitHub Actions Secrets before running it. No provider coverage or model promotion is claimed until real responses are inspected.

## V51 StrikerAPI five-league private probe
V51 supersedes the older StrikerAPI-only-odds status above. The collector now samples team xG/xGA for all five major leagues (including Premier League via the documented `soccer` slug), one odds snapshot per selected match, data freshness, and near-kickoff lineups under a hard per-run credit cap. See [SOURCE_INTEGRATION_STATUS_V51.md](SOURCE_INTEGRATION_STATUS_V51.md). Run manually from [Private StrikerAPI weekly probe](.github/workflows/private-strikerapi-probe.yml) after adding `STRIKERAPI_API_KEY` in GitHub Actions Secrets. Raw responses are ephemeral and are not committed or published as artifacts. Mocked regression tests passed: [Python regression tests run #5](https://github.com/ufukblt/Futbol/actions/runs/48974959109). This is still a source-coverage probe, not production model ingestion; model status remains HOLD pending real provider data and prospective validation.


## V52 PitchAPI contract and regression coverage
See [SOURCE_INTEGRATION_STATUS_V52.md](SOURCE_INTEGRATION_STATUS_V52.md). The PitchAPI date-response schema is checked against the official OpenAPI contract; malformed `data.matches` responses are flagged rather than treated as empty days. Provider regression CI now runs PitchAPI and StrikerAPI mocked tests together. This is contract/test hardening only: live API coverage and private raw-data ingestion still require secrets, storage permission and real provider responses.


## V53 lock and adapter integrity
See [SOURCE_INTEGRATION_STATUS_V53.md](SOURCE_INTEGRATION_STATUS_V53.md). Forecast locking now enforces the separate Form/xG/Harman50 schema and cutoff chronology; normalized fixture adaptation rejects duplicate exact fixture keys. The regression workflow includes these tests, but the expanded run must complete before they are marked PASS.


The StrikerAPI probe now requests venue-specific recent xG (home team at home, away team away) and documents the provider's point-in-time xG limitation. See V53 status and the source connection runbook; live coverage remains unverified until secrets are configured and the private probe is run.


Availability evidence is handled by a separate timestamped validator (`availability_evidence.py`). It distinguishes confirmed from predicted lineups and rejects unsupported injury/absence claims. Evidence remains excluded from model inputs until real source coverage and audit rules are verified.


Full regression validation now passes: GitHub Actions run #37 executed 46 tests successfully across provider collectors, forecast locking, normalized fixture adaptation, offline model, historical research validation and availability evidence. The workflow installs `requirements.txt` before running the suite. See [run #37](https://github.com/ufukblt/Futbol/actions/runs/48976299273).


Latest consolidated status: [SOURCE_INTEGRATION_STATUS_V54.md](SOURCE_INTEGRATION_STATUS_V54.md). Code and mocked regression layer passes 46 tests in Actions run #37; live provider credentials, licensing/storage approval and prospective match evidence remain external prerequisites.


StrikerAPI coverage probe now reports malformed schedule/team-stat response shapes separately from missing values and lists calls skipped by the credit cap. The expanded regression suite passes 49 tests in [Actions run #46](https://github.com/ufukblt/Futbol/actions/runs/48976515373).


The latest full regression run after documentation/workflow changes also passed: [Actions run #48](https://github.com/ufukblt/Futbol/actions/runs/48976552943).


The StrikerAPI probe now requires exact `team_id` matching and preserves null xG. Final V56 regression passed 51 tests in [Actions run #53](https://github.com/ufukblt/Futbol/actions/runs/48976739932).


V57 connects sanitized StrikerAPI team-level xG snapshots to the offline forecast engine through `--provider-team-strength`. Exact team/league/venue mapping and freshness gates are mandatory; see [offline model integration instructions](README_OFFLINE_MODEL.md) and [V57 status](SOURCE_INTEGRATION_STATUS_V54.md). Regression run #65 passed 55 tests: https://github.com/ufukblt/Futbol/actions/runs/48977013159.


## Latest audit

- V59 canonical workbook audit, model candidate findings, source-rights review and completed-fixture coverage correction: [SOURCE_INTEGRATION_STATUS_V59.md](SOURCE_INTEGRATION_STATUS_V59.md).
- The 529-match canonical workbook remains read-only. Its venue-aware and ridge team-strength models remain research candidates until prospective validation; the repository core engine is not a byte-for-byte implementation of those candidates.

## V62 chronology safeguard
The PIT xG history crosswalk now excludes same-day and future matches relative to each target fixture before selecting recent venue-specific history. The regression suite also checks that the collector's model input is accepted by the offline model loader. Latest validation: 65 tests passed in [Actions run #48979195566](https://github.com/ufukblt/Futbol/actions/runs/48979195566). Live API credentials/data remain unverified.


## V63 prospective lock readiness gates
See [SOURCE_INTEGRATION_STATUS_V63.md](SOURCE_INTEGRATION_STATUS_V63.md). The V63 branch adds strict source-snapshot identity/freshness checks, at least 10 strictly-prior matches per team, a 14-day team-history freshness gate, and complete xG across each team's last five matches before the corresponding model arm can lock. Form, xG and Harman50 remain separate; unavailable arms remain null. This is a research-only branch and does not change the canonical workbook or production release status.


## V65 — Independent xG-only evaluation

See [V65_XG_ONLY_EVALUATION.md](V65_XG_ONLY_EVALUATION.md) for the immutable pre-kickoff XGMind research-lock path, independent post-match scoring, source-rights boundary and current evidence status.
