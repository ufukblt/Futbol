# V156 — Critical Phase 1 gaps and source activation plan
Date: 2026-12-14
Phase 1: OPEN / HOLD. Phase 2 remains CLOSED.

## 1. New live evidence
### StrikerAPI
Workflow run 49358230002 completed successfully on 2026-12-14.
- Authenticated API response received through STRIKERAPI_API_KEY.
- Five event datasets reported fresh; last_updated 2026-12-14T18:05:22.933Z.
- One completed league-stage match sampled per target league.
- Shot rows: Premier League 34, La Liga 36, Bundesliga 28, Serie A 26, Ligue 1 33 (157 total).
- Both sides had shot rows and non-null xg_point_in_time for every returned shot in all five sampled matches (10/10 team sides).
- This is a five-match smoke sample, not full-season completeness or all-match coverage.
- No raw provider payloads or xG values published.

Credits:
- Workflow estimated 65 credits; last x-credits-remaining header was 443.
- This does not reconcile to an assumed 500-credit opening balance (57-credit difference). Treat provider header as the only observed balance; do not infer exact billing from script estimates. The new coverage workflow reads the live balance and hard-stops on missing balance headers or insufficient credit.

### StrikerAPI official rights and timing
Official usage-rights page permits storing while account remains open, own-model training, research, backtesting and derived commercial/betting forecasts; prohibits redistributing raw datasets/feeds/APIs and competing data services. No record revision history; corrections overwrite current records.
Official lineups are announced team sheets, usually about one hour before kickoff; they are not documented as predicted XI.
get_availability is not a medical injury feed: squad absence can mean injury, suspension, illness or coach selection. Never convert it into a confirmed injury.
xg_point_in_time is fitted only on earlier league seasons and is suitable as a historical PIT model field, but it does not create historical API record-revision snapshots.

## 2. Added operational coverage audit
New workflow: .github/workflows/private-strikerapi-season-xg-audit.yml
- Manual dispatch only.
- Season start year 2026 (2026/27).
- Up to eight most recent completed league-stage fixtures per league (up to 40 matches total).
- Uses per-league get_data_status, list_games and get_events(kind=shots).
- Hard estimated credit ceiling: 415; stops if provider credit header disappears or balance is too low.
- Reports per-league sample size, shot rows, both-side ordinary xG completeness and both-side xg_point_in_time completeness, penalties and unknown-team shots.
- No raw responses or individual xG values are published.
- Explicitly a sample, not a full-season census.

## 3. Probable XI decision
StrikerAPI is not the probable-XI source: its get_lineups endpoint returns announced lineups, normally about an hour pre-kickoff.
PitchAPI is selected as the primary probable-XI candidate because its official lineups documentation says predictions are available up to about 48 hours before kickoff and distinguishes predicted (confirmed=false, lineup_type) from confirmed sheets. Official PitchAPI terms last updated 2026-12-11 allow commercial use, research, publication and redistribution of API-returned data, subject to no warranty and no grant of exclusive rights over third-party competition data.
Repository workflow .github/workflows/pitchapi-lineup-snapshots.yml already exists, runs on a schedule four times daily and manually, collects only upcoming five-league fixtures and lineups within a 48-hour window, normalizes the status, and sends append-only records to private Supabase using GitHub OIDC.
However, no successful run of this specific lineup-snapshot workflow has yet been independently observed in the latest Actions records. Do not mark live predicted-XI ingestion complete until its own run shows usable predicted rows, source timestamps and hashes.
LeagueSpy offers a real predicted-lineup/injury JSON API but prices are quote-based and no free entitlement is established; keep as fallback only, not an activated source.
API-Football advertises 100 requests/day free and includes lineups/injuries, but free season restrictions and model-training/redistribution rights were not established in this audit; do not promote it.

## 4. Source separation and feature gates
- StrikerAPI xG/PIT xG remains an independent source namespace; never blend with PitchAPI, XGMind or 11footy.
- StrikerAPI historical event xG is post-match outcome data. Use only prior completed matches with source observation time <= forecast cutoff.
- Ordinary StrikerAPI xG is season-refitted; use xg_point_in_time for historical walk-forward research.
- Store retrieved_at_utc, provider last_updated, endpoint, request parameters, season, league, fixture ID, and SHA-256 for each captured response.
- Preserve null, missing, incomplete and paginated states; never impute zero or substitute another provider.
- StrikerAPI raw data may not be redistributed; keep it in private storage while account remains open.
- PitchAPI predicted and confirmed lineups remain separate; never treat predicted XI as confirmed.
- Absence from StrikerAPI availability is not an injury diagnosis.

## 5. Remaining hard blockers before Phase 1 closure
1. Run the new StrikerAPI 40-match 2026/27 xG coverage audit; obtain actual league-specific denominators and PIT/null rates. It is a bounded sample, so expand only if sample reveals material gaps and credits allow.
2. Run the existing PitchAPI predicted/confirmed lineup snapshot workflow and verify it produces usable five-league predicted rows. The repository's separate PitchAPI xG workflow has successful live runs, but that does not prove the lineup workflow ran.
3. Validate exact five-league probable-XI coverage, update cadence and player identity crosswalk; keep missing XI as UNKNOWN.
4. Finish source timestamp/hash checks and reconcile credit header/accounting against provider dashboard.
5. Keep 11footy quarantined from current-season pre-match use; 86% current-season played-match xG coverage and stale snapshot remain unresolved.
6. Verify prospective lock thresholds and at least the required real, immutable pre-kickoff observations; no synthetic locks.
7. Complete final provider rights matrix for every source independently.

## 6. Explicit status
- StrikerAPI authentication: PASS.
- StrikerAPI five-league freshness smoke sample: PASS (5/5).
- StrikerAPI sampled shot/PIT-xG completeness: PASS (5/5 sampled fixtures; 10/10 team sides).
- StrikerAPI full-season 2026/27 xG completeness: NOT VERIFIED.
- StrikerAPI probable XI: NOT PROVIDED / NOT APPROPRIATE.
- PitchAPI predicted-XI endpoint/docs and rights: VERIFIED DOCUMENTATION.
- PitchAPI predicted-XI live ingestion: WAITING FOR ITS OWN WORKFLOW RUN.
- Phase 1: OPEN / HOLD.
- Phase 2: CLOSED.
