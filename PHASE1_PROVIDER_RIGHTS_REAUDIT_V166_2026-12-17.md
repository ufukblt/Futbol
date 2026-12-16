# V166 — Phase 1 provider rights and point-in-time xG re-audit

Audit date: 2026-12-17  
Repository: `ufukblt/Futbol`  
Status: Phase 1 remains OPEN / HOLD. Phase 2 remains closed.

## Executive decision

**StrikerAPI is the strongest currently documented candidate for the primary five-league shot-level xG/PIT-xG collection track.** Its current official usage-rights page expressly permits storage, research, backtesting, training the user's own models, and commercial use of derived statistics and predictions on the free and paid plans, while the account remains open. Raw data/feed redistribution and league-rights claims remain prohibited.

This is a source-selection decision, not a production promotion. Existing five-league smoke tests establish that PIT shot xG can be retrieved in each target league, but they do not establish full-season PIT completeness or a reliable ongoing capture cadence. Keep the source isolated from PitchAPI, XGMind, 11footy, OpenPlay and the legacy xGTables/Sportmonks workbook.

## StrikerAPI — current official evidence

Official documentation:
- Usage rights: https://strikerapi.com/docs/usage-rights
- Timing and rights: https://strikerapi.com/docs/timing-and-rights
- Shot-map endpoint: https://strikerapi.com/docs/get-shot-map
- Match-event endpoint: https://strikerapi.com/docs/get-events
- Data atlas: https://strikerapi.com/docs/atlas

### Rights

- The provider states that stored data may be retained while the account is open and used for research, backtesting and training the user's own models.
- The provider expressly permits commercial apps and derived forecasts/probabilities, including betting research, subject to applicable local gambling laws.
- These permissions are stated to apply to free and paid plans.
- Raw data may not be passed on as a dataset, feed, file or API; raw odds/lines may not be redistributed in bulk.
- The provider does not grant league, club or federation rights.
- If a commercial product continues to use stored data, the account must remain open.

### Access, refresh and limits

- REST and MCP access.
- Free allowance: 500 credits per month, no card.
- Shot-map and match-event calls: 10 credits each.
- Request rate: 60/minute, reduced to 10/minute when credit balance is below 100.
- Non-odds match events and box scores update daily at approximately 10:00 UTC.
- Free-plan historical access is limited to the latest two seasons; older history requires a paid plan or credit top-up.
- Provider says records can be corrected/replaced after matches; no record-level revision history or per-dataset upstream source list is published. Save every response immutably with retrieval timestamp, request parameters, endpoint, match ID, provider model version and SHA-256.

### PIT xG and feature semantics

- Shot records expose both ordinary `xg` and `xg_point_in_time`.
- Ordinary `xg` is not as-of: provider says it is revalued using a model fitted on the season and adjacent seasons.
- `xg_point_in_time` is the provider's historical backtest field fitted only on earlier league seasons. Preserve its `model_version` (currently documented as `pit-scale-v2`).
- Shot rows expose a `penalty` boolean. This supports separately summing PIT xG and non-penalty PIT xG. Penalty PIT xG can be summed separately.
- Team xGA can be derived by summing the opponent's shot PIT-xG. It must be derived from the shot rows, not guessed from a team total.
- A reliable open-play/set-piece shot classification is not confirmed by the inspected response schema. Keep open-play xG MISSING until the event taxonomy is verified.
- `xg_point_in_time` does not mean the target match's shots are available before kickoff. Every shot from the target fixture is post-kickoff and must be excluded from that fixture's pre-match prediction.
- Provider's xG is a location model based on distance, angle, header/non-header and penalty conversion; it does not model pass quality, defenders, pressure or goalkeeper position. Treat it as one distinct provider model, not ground truth.

### Published 2026/27 five-league coverage snapshot

Provider league pages report 100% shot-map match coverage for the then-counted 2026/27 fixtures:

| League | Matches listed | Coverage | Page's count date |
|---|---:|---:|---|
| Premier League | 150 | 100% | 2026-12-15 |
| La Liga | 153 | 100% | 2026-12-13 |
| Bundesliga | 117 | 100% | 2026-12-16 |
| Serie A | 148 | 100% | 2026-12-15 |
| Ligue 1 | 126 | 100% | 2026-12-15 |

These are provider-published coverage counts, not our own row-level verification. The previous private smoke tests sampled shot-level xG and PIT xG in all five leagues, including the Ligue 1 recovery sample. Do not upgrade this to complete operational ingestion until every expected match is reconciled and PIT-null rates are measured from the actual responses.

### Cost implication

The free 500-credit allowance supports at most 50 calls at 10 credits each before other endpoints consume credits. This is suitable for narrow, prioritized rolling-history collection and smoke tests, not an assumed full-season shot archive. The existing collector's explicit credit cap and no-raw-payload publication policy should remain. Do not raise the budget or add a paid plan without a separate approval.

## Other xG sources — current disposition

| Source | New/current evidence | Phase 1 decision |
|---|---|---|
| XGMind public archive | Its current GitHub README advertises 25,676 completed matches with non-null match-level home/away xG, a 30-day lag, and a CC-BY-4.0 claim. It does not provide shot-level xG or demonstrated PIT model values. GitHub repository metadata still does not expose a recognised licence field/root licence file, and the upstream xG source/model provenance is not disclosed. | Historical parity/research only. Do not treat the README claim alone as sufficient clearance for commercial training or as a pre-match feed. Preserve source separation. |
| OpenPlay | The v0.1.0 release page advertises 26,536 event-covered matches, about 669k shots with xG, and CC-BY 4.0 attribution. However, the release-tag API lookup was rechecked and returned 404; data assets/checksums remain unavailable to our ingestion workflow. Public match URLs point to WhoScored, and the upstream data-rights chain remains unresolved. | Strong historical benchmark candidate, but blocked on retrievable official assets, checksum verification and upstream rights clarification. No ingestion claim. |
| 11footy | Repository explicitly states CC BY-NC 4.0. | Non-commercial only. Do not use for commercial betting-model training or commercial deployment without a separate written grant. |
| PitchAPI | Existing private samples and predicted-XI work remain a separate provider track. Betting/product integration rights and upstream provenance remain subject to written clarification. | Private research only; never merge its xG with StrikerAPI. |
| xGTables / Sportmonks | Legacy 529-match workbook contains its values, but new training/automation rights have not been established. | Preserve the existing archive; no new automated ingestion or production training. |
| Understat / StatsBomb Open Data | Useful historical references, but current rights/coverage scope is insufficient for unrestricted five-league commercial model training. | Separate research-only tracks pending explicit rights and coverage proof. |

## Required implementation gates before StrikerAPI xG can enter a model

1. Run the existing authenticated five-league PIT probe using the configured secret; do not expose the key or raw payloads.
2. For each league and season, reconcile provider game IDs to canonical fixture IDs and count expected matches, returned matches, full/partial/no shot coverage, and PIT-null shot rows.
3. Save immutable response manifests: endpoint, parameters, provider game ID, canonical match ID, league, season, kickoff UTC, retrieved-at UTC, provider update timestamp if present, model version, HTTP status, credits used and SHA-256.
4. Reject any snapshot retrieved after the target fixture kickoff for that target's pre-match feature set.
5. Aggregate only prior completed fixtures into venue-specific team histories. Compute xG, npxG and xGA only from valid PIT shot values; preserve unknown values as null.
6. Keep open-play/set-piece xG missing until a documented shot situation field is verified.
7. Compare the StrikerAPI track with other providers only in separate parity reports. Do not blend rows, IDs, xG scales or model coefficients.
8. Keep the raw payload private and never publish raw shots or provider data as a redistributable dataset.
9. Re-run chronological walk-forward tests separately for each provider/model. No coefficient changes or model promotion from source documentation alone.

## Other Phase 1 gates still open

- The 2026/27 canonical workbook's 385-match retrospective sample still cannot produce three date-cluster windows with at least 20 Bundesliga matches each (best partition 18/19/24). Do not split same-day clusters or lower the threshold.
- The separate OpenFootball 2014/15–2025/26 Form-only cohort has already passed its own three-window historical test (21,589 completed results); it does not close xG/Harman validation.
- The 100-lock requirement is exceeded numerically by the current Form-only prospective candidates; the latest local lock-hash audit passed 390/390. Continue independent snapshot-content and append-only audit verification.
- Probable XI, confirmed XI and injury coverage must be evidenced independently for all five leagues with pre-kickoff timestamps.
- Complete historical result audits and all required source/licence evidence before Phase 1 closure.

## Sources

- StrikerAPI rights: https://strikerapi.com/docs/usage-rights
- StrikerAPI timing: https://strikerapi.com/docs/timing-and-rights
- StrikerAPI shot-map schema: https://strikerapi.com/docs/get-shot-map
- StrikerAPI event schema: https://strikerapi.com/docs/get-events
- Premier League coverage: https://strikerapi.com/data/premier-league-shot-data
- La Liga coverage: https://strikerapi.com/data/la-liga-xg-shot-data
- Bundesliga coverage: https://strikerapi.com/data/bundesliga-xg-shot-data
- Serie A coverage: https://strikerapi.com/data/serie-a-xg-shot-data
- Ligue 1 coverage: https://strikerapi.com/data/ligue-1-xg-shot-data
- XGMind public archive: https://github.com/ddzyx/xgmind-football-xg-dataset
- OpenPlay release: https://github.com/nlbair/openplay/releases/tag/data-v0.1.0
- 11footy licence and dataset: https://github.com/fm-devlab/11footy-dataset

No model coefficients, canonical workbook rows, historical locks, prediction records or audit rows were modified by this source re-audit.
