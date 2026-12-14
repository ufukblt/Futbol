# Phase 1 — independent lineup-source audit V83
Date: 2026-12-14 (UTC)
Status: HOLD — no Phase 2 transition.

## User constraints preserved
- No live xG polling is required.
- Search for lineup providers other than StrikerAPI.
- Keep providers independent; no source blending.
- Missing or unverified data remains UNKNOWN.
- No retroactive forecast locks, no backdating, no invented timestamps.
- Preserve the 529-match canonical archive and existing provider rights restrictions.

## Findings from official/public source material

### 1. OpenFootballBase-Data — historical validation only
Repository: https://github.com/florentfougeres/OpenFootballBase-Data
Latest inspected release: Data 1.46.4, published 2026-12-13.
Official data dictionary:
https://github.com/florentfougeres/OpenFootballBase-Data/blob/main/docs/en/data-model.md

Verified:
- A `match_lineup` table exists with 101,443 rows in the published data dictionary.
- Coverage is explicitly listed for Premier League, Bundesliga, La Liga, Serie A and Ligue 1 (plus Austrian Bundesliga), since 2025/26.
- Fields include match_id, side, seq, player_name, player_qid, role=start/sub, minute and captain.
- Release manifest contains per-file row counts and SHA-256.
- Match lineups are match records, not time-stamped pre-kickoff observations. The schema does not provide a lineup publication timestamp or a confirmed/predicted state.
- The source says lineups are present when the source provides them; it does not claim complete coverage of every fixture.
- Data is built from Wikipedia (CC BY-SA 4.0) and Wikidata (CC0); attribution/source revision is provided. Share-alike obligations apply to adapted Wikipedia-derived data.

Decision: eligible for a separately labelled historical lineup cross-check after release-level hash verification and match-level reconciliation. NOT eligible as prospective pre-match lineup evidence, forecast-lock input, or proof of publication time. Never backdate it.

### 2. SoccerDataAPI — reject as a durable provider
Official coverage page:
https://soccerdataapi.com/coverage/
Official docs:
https://soccerdataapi.com/docs/

The former service advertised projected/live lineups and a free tier of 75 requests/day, but its own current site states it has moved to StatPal and existing customers can use the old API only until 2027-01-01. Coverage table identifies all five target leagues, but lineup-specific per-league availability is not separately demonstrated in the visible table.

Decision: do not build a new long-lived integration against a service scheduled to close in 18 days. StatPal is a paid replacement, not a free source.

### 3. StatPal — technically interesting, not free
Official site: https://statpal.io/
- Advertises projected and confirmed lineups, match endpoints, and a demo.
- Current public pricing is paid; 14-day trial is not a free ongoing plan.
- Public marketing claims 1,000+ leagues and typical 5–15 second live latency, but that does not prove lineup coverage by each of the five target leagues.
- No complete rights conclusion has been made from the material reviewed.

Decision: do not adopt for the user's free-source requirement. A trial must not be mistaken for a free production source.

### 4. Soccer Data (soccer-data.co) — reject for free-only requirement
Official docs: https://soccer-data.co/docs/reference/matches/lineups
Official terms: https://soccer-data.co/terms
- Lineup endpoint separates predicted, official and played states; bench publication is separately flagged.
- Official team sheet usually arrives about an hour before kickoff.
- Terms permit caching and use in one's own product while the subscription is active, but prohibit raw-feed/data redistribution.
- Current pricing page states Pro $19/month; there is no free tier.

Decision: good technical semantics, but not free and not selected.

### 5. football-data.org — insufficient on free tier
Official coverage: https://www.football-data.org/coverage
- Free tier includes all five target leagues for core competition data.
- Lineups are a paid Deep Data add-on; free tier is not sufficient for this task.

Decision: do not use as free lineup provider.

### 6. 11footy — historical dataset, non-commercial
Repository: https://github.com/fm-devlab/11footy-dataset
- Includes lineups for the five top European leagues and other competitions.
- Dataset is CC BY-NC 4.0.
- Does not establish prospective publication timestamps or pre-kickoff capture.
Decision: keep separate; do not use in commercial/betting workflows without a different written licence.

### 7. StrikerAPI
Explicitly excluded from this alternative-provider search per user instruction. Existing repository integration remains separate and is not being proposed as the alternative.

## Current pipeline failure root cause
The most recent PitchAPI lineup job failed at the first date request with HTTP 429 and provider message DAILY_QUOTA_EXCEEDED (15,000 requests/day; reset 00:00 UTC). The normalizer and Supabase ingest steps were not reached. The latest Supabase check still showed 0 lineup rows and 9 forecast locks.

Operational decision:
- Do not retry during an exhausted quota window.
- Keep the xG polling workflow disabled as already decided.
- Inspect the next scheduled lineup run after quota reset; if it fails again, stop repeated retries and audit every workflow consuming the same provider key.
- Preserve the collector's raw hash and strict pre-kickoff checks.
- No provider is promoted until an actual pre-kickoff payload passes the normalizer and is inserted append-only.

## Evidence-based source decision
| Provider | Five-league coverage | Lineup type | Time evidence | Cost/licence | Decision |
|---|---|---|---|---|---|
| OpenFootballBase | Explicit since 2025/26 | Historical match lineup | No pre-kickoff timestamp | CC BY-SA 4.0 / Wikidata CC0 | Historical QA only |
| SoccerDataAPI | Five leagues listed | Projected/live claimed | Endpoint examples, but legacy service sunset 2027-01-01 | Old free tier, service closing | Reject for durable integration |
| StatPal | 1,000+ leagues claim; exact XI coverage not fully checked | Projected/confirmed claimed | Not fully verified per league | Paid after trial | Reject for free-only |
| Soccer Data | 1,100 competitions claim | Predicted/official/played | Official sheet usually ~1h pre-kickoff | Paid Pro | Reject for free-only |
| football-data.org | Five leagues in free core coverage | Lineups paid add-on | Not relevant to free tier | Paid Deep Data | Reject for free-only |
| 11footy | Five leagues | Historical lineup | No pre-kickoff capture proof | CC BY-NC 4.0 | Separate non-commercial research only |
| PitchAPI | Existing five-league ID mapping | Predicted + confirmed | Provider documents explicit confirmed flag | Free quota exhausted at last attempt; rights review pending | Keep as current test candidate, not yet operationally validated |

## Next executable steps
1. Allow one PitchAPI lineup workflow to run after quota reset; inspect the run log before retrying.
2. Audit all workflows that use PITCHAPI_API_KEY to identify quota consumers; do not infer that the lineup workflow alone exhausted the quota.
3. If a real lineup payload is collected, validate both sides independently: confirmed status, exactly 11 unique starters, pre-kickoff observed_at, match/league identity, SHA-256 and duplicate check.
4. Use OpenFootballBase only for retrospective match-lineup comparison; never for prospective locks.
5. Continue searching for a free alternative with explicit five-league coverage, pre-kickoff timestamp, confirmed XI flag and acceptable model-training rights. If no provider meets all gates, retain UNKNOWN rather than substituting an unverified source.

## Closure decision
Phase 1 remains HOLD. The existence of historical lineup files does not close the prospective lineup gate. Phase 2 remains blocked until actual evidence satisfies the closure audit.
