# PHASE 1 — OpenPlay-independent xG source recovery plan
Date: 2026-12-14
Repository: ufukblt/Futbol

## Decision
OpenPlay remains BLOCKED and is not a dependency. Phase 1 xG coverage will be pursued through independent provider lanes. No provider values are blended.

## Source lanes

### Lane A — Football Charts (historical team-match xG)
- Five target leagues have exact country+competition mapping in the V120 audit.
- Historical team-match xG is available on the paid Personal/All-Seasons offer; provider states history back to 2015 except 2019/20, with league/season variation.
- Provider states xG coverage across 66 leagues for recent seasons; xG is team-match level, not shot-level.
- Free tier is results/probabilities, not historical xG.
- Use only after acquiring the permitted plan and capturing a dated raw response, source version, match identity, request parameters and SHA-256.
- Rights gate: Personal plan is described for personal/academic/modelling use. Do not assume commercial product use, raw redistribution, or unrestricted model training. Obtain written clarification before production/commercial use.
- Current role: candidate for historical team xG and closing odds; not yet imported into canonical model.

### Lane B — XGMind
- Preserve source table and existing quarantines/candidate view.
- Candidate view has 6,719 rows after quarantining 882 known foreign-club rows, but is not certified clean.
- Keep XGMind's xG in a separate provider namespace.
- Required before approval: upstream competition provenance, season-by-season competition authenticity, historical observation-time semantics, written license/training/retention rights, and independent duplicate/coverage audit.
- Never use candidate values as verified model inputs until these gates pass.

### Lane C — StrikerAPI (prospective shot-level snapshots)
- Candidate for prospective event/shot-level capture, not historical reconstruction.
- xg_point_in_time describes model vintage and is not proof that the event record was observed before kickoff.
- Capture only prospectively with UTC observed_at, kickoff_utc, provider match ID, request parameters, raw-response SHA-256 and schema version.
- Free allowance is small; use a strict sample budget.
- Rights documentation permits research, backtesting, own-model training and derived commercial outputs while account is active; raw feed redistribution is prohibited.
- No API key/account connected in this environment. Do not mark this lane live until credentials and a successful test exist.

### Lane D — StatsBomb Open Data (benchmark only)
- Useful event/shot-level benchmark for selected competitions/seasons.
- Coverage is not continuous across all five leagues/seasons.
- Do not fill missing league-season coverage by extrapolating or treating a selected sample as representative.
- Preserve source attribution and exact dataset version; no assumption of blanket commercial rights.

### Lane E — 11footy and Understat (restricted/hold)
- 11footy dataset is CC BY-NC 4.0: non-commercial only. Excluded from commercial/production model training unless separate written permission is obtained.
- Understat offers shot-level xG on its site, but no clear open data license was found; automated access is also blocked by the site's robots policy reported in the December 2026 source census. Do not build an unauthorized scraper or redistribute extracted data.

## Canonical data design
Keep provider-specific tables/namespaces:
- football_charts_match_xg
- xgmind_match_xg
- strikerapi_shot_snapshots
- statsbomb_benchmark_events

Required common metadata on every captured record:
- provider, provider_match_id, canonical_match_id (only after exact crosswalk)
- league_country, league_name, season, kickoff_utc
- observed_at_utc, retrieved_at_utc, source_version, schema_version
- request_parameters, raw_payload_sha256, payload_size_bytes
- license_status, permitted_use, training_permission, redistribution_permission
- validation_status and explicit missing/unknown reason

Do not treat retrieved_at_utc as observed_at_utc. Do not backdate historical records into pre-match snapshots. Post-kickoff xG must not become pre-kickoff model input.

## Approval gates
1. Exact country+league mapping and official club membership checks.
2. Season coverage quantified per league; missing seasons stay missing.
3. Hash verification of raw files/responses and immutable source manifest.
4. Rights documented separately for access, retention, research, model training, commercial derivative use and redistribution.
5. At least 100 genuine prospective immutable locks (minimum 20 per league) remain a separate Phase 1 closure requirement.
6. Three chronological walk-forward windows per league and full calibration scorecard remain mandatory.

## Immediate execution order
1. Keep OpenPlay disabled.
2. Continue exact-mapped Football Charts coverage and schema/season audit; do not import paid historical xG without permitted access and rights review.
3. Continue XGMind provenance and competition-cleanliness validation; candidate view remains quarantined from verified inputs.
4. Run StrikerAPI only after a user-provided GitHub Actions secret/account is available; never fabricate credentials or snapshots.
5. Use StatsBomb strictly as a selected-sample benchmark.
6. Keep 11footy and Understat out of production until rights/access are resolved.

## Current conclusion
OpenPlay is replaceable as a dependency. It is not yet replaced by a fully approved five-league shot-level historical source. Football Charts is the strongest practical historical team-xG candidate; StrikerAPI is the prospective shot-level candidate; StatsBomb is a limited benchmark. Phase 1 remains OPEN.
