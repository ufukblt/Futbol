# V76 — BSD Provider Qualification Review
Date: 2027-01-02 (Europe/Istanbul, UTC+3)
Branch: v76/bsd-provider-qualification-20270102
Base: V75
Scope: Documentation and public-source review only. No API token was supplied; no authenticated API calls or ingestion were performed.

## Decision
BSD (Bzzoiro Sports Data) is a **CONDITIONAL RESEARCH CANDIDATE** for a separate provider-isolated pilot. It is not approved for production, model training, historical backfill, or Phase 1 lock eligibility yet.

## Public documentation verified
- Football API v2 is documented as free with token authentication and coverage of 110+ competitions. Base URL: https://sports.bzzoiro.com/api/v2/ . v1 is retired; v2 must be used.
- League/season discovery is dynamic: GET /leagues/, then GET /leagues/{id}/season/ and use the returned season_id for events. Never hardcode season IDs.
- Events support league_id, season_id, status, date range and pagination (limit max 200).
- Public documentation says API data can be retained internally, archived as snapshots, used for internal R&D, backtesting, model development/evaluation and AI/ML training. Derived outputs can be published/sold if they cannot reconstruct substantial raw data. Raw data resale, sublicensing and substantial standalone redistribution are prohibited.
- BSD's license covers BSD compilation, structure, identifiers, normalization, calculations, models and predictions. BSD says its data is compiled from public sources, third-party providers and its own calculations; it does not claim third-party rights and assigns the user responsibility for ensuring third-party rights and legal compliance, including gambling laws.
- Public docs identify per-shot xG and separate flags: root xg_estimated; each shotmap entry xg_estimated; each stats-side xg.estimated; xG-per-minute estimated. true=BSD estimate, false=measured, null=not classifiable/no value. Team aggregate may be measured while one or more shots are estimated.
- BSD says nearly half of shotmap matches contain at least some BSD-estimated xG. Some competitions are estimated end-to-end. Therefore never collapse measured and estimated xG into one series.
- Shotmap and aggregate stats can disagree because they are sourced independently. Shootout shots must be excluded from xG; repeated shot rows can occur. Documentation reports residual shot-count differences even after feed settlement.
- Odds last_update_at means last time BSD queried upstream, not the time a price changed. It is not a provider-origin observation timestamp. Refresh intervals are scheduled (15 min live, 30 min within 24h, 4h further pre-match).
- Lineups endpoint distinguishes confirmed, predicted and unavailable. Predicted lineups are model output, not official teamsheets. Docs state predictor coverage percentages but these are BSD-reported measurements, not independently audited.
- Free football API daily quota is documented as 7,500 requests/day, reset at midnight UTC; hot-endpoint IP burst limits also apply. Per-bookmaker prices and some odds features require paid plans; do not use them.

## Five-league status
The documentation establishes API mechanisms, not actual current-season availability for each of the five target leagues. The live API's /leagues/ and /leagues/{id}/season/ endpoints require an API token. No token was available in this review. Consequently:
- Premier League 2026/27: UNKNOWN — API not queried.
- La Liga 2026/27: UNKNOWN — API not queried.
- Bundesliga 2026/27: UNKNOWN — API not queried.
- Serie A 2026/27: UNKNOWN — API not queried.
- Ligue 1 2026/27: UNKNOWN — API not queried.
No competition IDs, season IDs, match counts or coverage percentages are inferred from marketing pages or examples.

## Point-in-time / provenance assessment
The documentation's odds fields describe BSD's own polling schedule and last query time, not the upstream bookmaker's publication time. They are insufficient alone to prove that a price was first available to the public at that time.
For every captured response, a pilot must preserve:
1. request URL and parameters (excluding credentials);
2. response bytes exactly as received;
3. HTTP status and response headers, including rate-limit/cache headers;
4. collector observed_at_utc and Istanbul-local conversion;
5. SHA-256 of raw response bytes;
6. event ID, league ID, season ID, kickoff and event status;
7. xg_estimated root and per-shot/per-team flags;
8. lineup_status and updated_at, distinguishing predicted from confirmed;
9. separate provider-native timestamps where present;
10. an append-only capture log and independent replay/hash verification.

A single observation before kickoff proves only that BSD returned the value at capture time. It does not prove the value was available at an earlier historical time. Do not manufacture historical PIT records from current API responses.

## Proposed isolated pilot (no production writes)
1. Obtain a free BSD token through the provider's own registration flow; keep it in a secret store, never in GitHub files or logs.
2. Query /leagues/ with pagination and map only the five target competitions by verified IDs and country/name.
3. Query each league's current-season endpoint; require season year 2026/27 and is_current=true before continuing.
4. Query upcoming and finished fixtures for each season; record coverage, null rates, duplicate IDs and team identity stability.
5. Select a small, representative set of fixtures per league. Fetch event detail, availability, stats, shotmap, lineups and injuries/availability only when available.
6. Keep measured xG, estimated xG, missing xG and BSD aggregate xG in separate fields/series. Exclude any match with estimated xG from the measured-xG training cohort.
7. Capture the same upcoming fixtures repeatedly at controlled intervals, respecting quotas, to measure revision frequency and timestamp semantics. Do not treat BSD's last_update_at as upstream publication time.
8. Check license and upstream source-rights questions with BSD in writing, especially use for a private football prediction/betting-analysis model in Türkiye and retention of raw snapshots.
9. Run independent validation and SHA-256 replay locally. No raw data or token in public repository.
10. Only after all gates pass, submit a separate proposal for a BSD-only ingestion adapter. No cross-provider joins except canonical fixture identity mapping, and never overwrite source-native records.

## Acceptance gates
- Free tier only; no paid endpoints or add-ons.
- Five target league IDs and current season IDs verified from API responses.
- Current-season fixture coverage independently measured for each league.
- Raw response hash independently recomputed and reproducible.
- Actual observation timestamps and any upstream timestamps clearly distinguished.
- Measured vs estimated xG separated at shot and team levels.
- Predicted and confirmed lineups separated.
- Third-party source provenance and applicable rights clarified in writing.
- Internal betting-analysis use and applicable Turkish legal compliance reviewed.
- At least 30 days of prospective PIT capture before considering the source for live pre-match inputs.
- BSD records remain in a separate provider namespace; no modifications to XGMind, 11footy, OpenPlay or the 529-match archive.

## Current outcome
- Documentation review: PASS.
- Free-tier availability in documentation: PASS.
- Five-league 2026/27 live coverage: UNKNOWN.
- Raw API quality and schema in actual responses: NOT TESTED.
- Actual response hashes: NOT TESTED.
- PIT semantics / upstream publication provenance: NOT VERIFIED.
- Third-party upstream rights for all supplied content: NOT CLEARED.
- Production approval: NO.
- Phase 1 acceptance contribution: 0 locks.

## Official references
- https://sports.bzzoiro.com/docs/football/
- https://sports.bzzoiro.com/docs/football/events/
- https://sports.bzzoiro.com/docs/football/leagues/
- https://sports.bzzoiro.com/docs/conventions/
- https://sports.bzzoiro.com/docs/api-license/

## Safety
No main branch changes. No PR merges. No Supabase writes. No model coefficient changes. No archive or forecast-lock mutation. No raw BSD response payloads or credentials committed.
