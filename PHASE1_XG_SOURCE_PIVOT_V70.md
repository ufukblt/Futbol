# V70 — xG source pivot: free-first architecture

**Date:** 2026-12-13  
**Decision:** Stop treating StrikerAPI as the primary xG source. It is optional only; no workflow may depend on its paid tiers or monthly credit allowance.

## 1. Primary candidate: PitchAPI Free

Provider documentation currently states:
- €0 plan, no card, 15,000 requests/day and 600 requests/minute (live snapshot 60/minute).
- All 77 competitions and all endpoints on the free plan, including the five target leagues.
- Current season and previous season are available without upgrading.
- Shot-level `expected_goals`, xGOT and shot coordinates are included.
- Terms updated 2026-12-11 permit research, internal tools, commercial use, redistribution and derivative works without an attribution requirement.
- Provider separately states it is not a licensed feed for broadcast or betting integration. Do not represent this as a licensed sportsbook/broadcast feed or resell it as one. Internal model research/analysis must remain within the published terms and applicable law.

Official references:
- https://pitchapi.dev/pricing
- https://pitchapi.dev/terms
- https://pitchapi.dev/xg-api
- https://pitchapi.dev/docs/shots
- https://pitchapi.dev/docs/matches
- https://pitchapi.dev/docs

## 2. Historical challenger: OpenPlay

Use OpenPlay as the historical, independent challenger/benchmark:
- CC-BY 4.0 data licence; attribution: "openplay (Noah Bair)".
- Five-league event/xG snapshot from 2014/15 through 2025/26.
- Published coverage: PL 4,556/4,560; La Liga 4,559/4,560; Serie A 4,549/4,561; Bundesliga 3,670/3,672; Ligue 1 4,229/4,236 matches with events.
- v0.1.0 is explicitly a preview snapshot; 2026/27 is not included.
- Never treat it as a live/current-season feed or merge its xG values numerically with PitchAPI xG. Provider xG models differ.

References:
- https://github.com/nlbair/openplay
- https://github.com/nlbair/openplay-py

## 3. Source roles and model separation

| Track | Source | Permitted role | Not permitted |
|---|---|---|---|
| Current-season xG | PitchAPI Free | Build recent team xG for/against, shot volume, npxG where available, home/away splits for upcoming fixtures | Claim historical point-in-time reconstruction unless timestamps prove it |
| Historical xG challenger | OpenPlay CC-BY 4.0 | Independent historical comparison and robustness tests through 2025/26 | Treat as 2026/27 live data or silently pool with PitchAPI |
| Form | Existing verified results/form pipeline | Independent Form model | Import xG values into Form features |
| Harman | Existing Harman model | Remains methodologically separate | Blend or overwrite without an explicit test |
| StrikerAPI | Optional/disabled by default | Only if a future specific field is unavailable elsewhere and free allowance is sufficient | Mandatory dependency; paid-plan assumption |

## 4. Critical data rules

1. Store provider identity, competition, provider match ID, team IDs, kickoff UTC, retrieved-at UTC, endpoint, response hash and schema version.
2. Use exact team/match identity reconciliation. No fuzzy team matching or guessed IDs.
3. For recent-form features, include only completed matches with kickoff strictly before the target fixture. Keep home and away venue splits separate.
4. Sum per-shot `expected_goals` to derive team xG; cross-check against provider match/team stats when both exist. Record discrepancies; do not silently choose whichever looks convenient.
5. Treat missing shots, unavailable analytics, null xG, incomplete pages and provider errors as missing/failed, never zero.
6. Never mix PitchAPI and OpenPlay xG in one numeric time series. Preserve `source_model` on every value.
7. For a historical backtest, do not claim pre-kickoff availability of a value unless its original publication/capture timestamp is available and at/before the forecast cutoff. A post-match observation can be used for future fixtures, not retroactively as a pre-match historical feature.
8. Do not commit API keys, raw provider responses, private workbooks or match-level private snapshots to this public repository.
9. Do not promote the source to production based on mocked tests. Require a real five-league run, field-level coverage report, freshness report, schema validation and model comparison.

## 5. Existing implementation status

- `pitchapi_collector.py` and `test_pitchapi_collector.py` already exist in the repository. The collector currently captures raw date/match endpoint snapshots; it is not yet the complete normalized recent-team-xG feature pipeline.
- The existing collector's endpoint list is broader than needed for xG. The next implementation step is to add a minimal, quota-aware completed-match xG collector that fetches only match identity/stats/shots and emits normalized per-match and venue-specific team aggregates.
- Do not run the legacy StrikerAPI private probe as a prerequisite.
- The V69 StrikerAPI-only decision is superseded by this V70 decision; retain V69 as historical audit evidence.

## 6. Only external prerequisite

Create a free PitchAPI key and add it in GitHub repository Settings → Secrets and variables → Actions as `PITCHAPI_API_KEY`. Never paste the key into chat, a source file, an issue, or a commit.

Until the key exists, code and mocked tests can be prepared, but live provider coverage remains unverified. No forecast should be blocked from the independent Form track solely because xG is unavailable; the xG track remains explicitly missing and the Harman track remains separate.
