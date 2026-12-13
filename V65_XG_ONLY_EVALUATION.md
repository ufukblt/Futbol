# V65 — XGMind independent evaluation and prospective lock path

**Status:** research-only implementation; CI pending. No forecast is promoted to production.

## 1. Why a new evaluation layer is required

The V64 XGMind scorer emits \`DRAFT_XG_ONLY_NOT_LOCKED\` rows. The 137 bootstrap and 61 lagged-archive rows are not immutable forecast locks and must not be backfilled into a prospective success rate. The V64 blocker register reports zero genuine locks.

## 2. Prospective XGMind research locks

\`lock_xgmind_forecasts.py\` converts only newly generated, still-future xG-only forecast rows into immutable research locks. It requires:

- the exact fixture ID and ESPN event ID;
- a fresh ESPN snapshot and \`fixture-reconciliation-v2\` record marked \`MATCHED\`;
- exact league, home-team and away-team identity plus kickoff agreement within 15 minutes;
- scorer creation time, input cutoff and source snapshot timestamps in valid chronological order;
- XGMind CC BY 4.0 licence, source SHA-256, baseline SHA-256 and fixture snapshot SHA-256;
- prior xG sample counts, strictly pre-kickoff team history and the 45-day freshness gate.

Form and Harman50 remain \`null\`. No provider series is averaged. \`model_ingestion_enabled\` remains false.

The forecast locker chronology is corrected to the actual order: source/input cutoff <= forecast creation <= lock time < kickoff. This permits a model run to occur after retrieving its source snapshot while preventing future-dated or late-created forecasts.

## 3. Independent post-match evaluation

\`audit_completed_forecasts.py\` writes the actual ESPN score to a separate audit file and references the immutable lock hash. \`evaluate_locked_forecasts.py\` is read-only and accepts only:

1. a hash-verified forecast lock created and locked before kickoff;
2. a hash-verified result audit after kickoff;
3. a matching lock hash and outcome-source provenance.

Metrics are reported separately for xG, Form and Harman50: score-grid NLL, 1X2 log loss, 1X2 Brier, 1X2 accuracy, exact-score Top-1, Top-3 coverage and home/away goal MAE. Paired xG-vs-Form and xG-vs-Harman50 comparisons use date-cluster bootstrap intervals. No model promotion is performed.

## 4. Current evidence boundary

- Historical XGMind archive: 6,719 paired-xG matches across the five leagues, latest match date 8 Nov 2026 in the current verified snapshot; 30-day distribution lag.
- V64 scorer: 137 bootstrap and 61 lagged-archive draft forecasts in the inspected output. These remain drafts, not eligible prospective observations.
- Genuine immutable xG-only locks: 0 at the V64 checkpoint.
- Independent completed-result evaluation sample: 0 eligible xG-only lock/audit pairs.
- Current live xG provider: not closed. PitchAPI is a strong free technical candidate for internal research, but its docs explicitly say it is not a licensed betting-integration feed. No API key or representative live payload has been verified. StrikerAPI free quota is insufficient for full five-league all-match event history; OpenFootAPI Developer is a paid challenger. No provider is promoted.

## 5. Release boundary

This work is a research evaluation/locking layer only. It does not close the live xG feed, source-rights, result-completeness, lineup/injury, odds, persistent archive, 100-lock, three-window or production release gates. The V64 production status remains HOLD.


## Current xG source decision — 2026-12-13

### PitchAPI
- Free tier: 15,000 requests/day, all 77 competitions and all 44 endpoints, current and previous season; shot-level xG and xGOT.
- Terms updated 11 Dec 2026 permit internal tools, research, commercial use and redistribution of returned data. However the product documentation explicitly states it is not a licensed feed for betting integration. The current XG Mind use is therefore restricted to a private research/coverage probe until written clarification is obtained; no betting-product integration or production promotion.
- The published docs do not establish a point-in-time xG model calibration guarantee. A source snapshot timestamp alone does not prove the provider's xG model was trained without future-season outcomes. This remains a model-provenance gate.
- The private collector and sanitized coverage report already exist. The private workflow is scheduled daily; it makes no requests if the PITCHAPI_API_KEY secret is absent, stores raw payloads only under the ephemeral runner directory, publishes sanitized coverage and deletes raw payloads.

### StrikerAPI
- Free plan: 500 credits/month. Exact shot-level xg_point_in_time is available through get_events / get_shot_map, at 10 credits per match-level event or shot-map request. This is suitable for point-in-time research, but the free quota cannot sustain all-match five-league collection.
- get_team_stats costs 5 credits but its documented method includes league and cup stages; its xg is not the point-in-time shot field. It is not substituted into the league-only XGMind pipeline.
- The provider updates events daily and overwrites corrected records without record-level revision history. We retain source snapshots and hashes where used.

### Decision
No provider is certified as a complete, timestamped, free, rights-cleared five-league xG feed for production betting integration. PitchAPI is the best broad-coverage research probe; StrikerAPI is the best point-in-time xG challenger but quota-limited. XGMind's lagged archive remains a separate historical source. No provider values are averaged or silently substituted.