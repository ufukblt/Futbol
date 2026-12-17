# V173 — Phase 1 historical xG/Harman and prospective lock status

Date: 2026-12-17  
Status: Phase 1 remains OPEN / HOLD. Phase 2 remains closed.

## 1. Rolling XGMind 30-day historical QA — PASS

Integrated run: `50096677337`  
Evidence artifact: `phase1-five-league-prior-xg-evidence`  
Pinned XGMind source CSV SHA-256: `d3a3e0a013d80fde3fcf458087d209f12d9a7d18fb980052251ef5af215a1afb`.

Method:
- Form history and target results remain in the separate OpenFootball/canonical workbook track.
- XGMind supplies xG history only; no provider xG sources are blended.
- An XGMind observation is eligible only when its match date plus 30 days is strictly earlier than the target date.
- Prior-season XGMind rows are cross-checked against the full five-league OpenFootball result archive.
- Current-season XGMind rows are cross-checked against current canonical workbook results.
- Exact score mismatch quarantine is enforced; same-day target clusters remain indivisible.
- The 30-day lag is a conservative provider-publication-delay proxy. XGMind does not provide record-level captured_at timestamps; this is not record-level PIT proof.

Source audit:
- 2,250 source rows across the five leagues.
- 1,604 rows accepted after exact independent score cross-check and 30-day availability rule.
- 646 rows quarantined because no independent score cross-check was available.
- 0 score conflicts.
- 1,752 OpenFootball historical cross-check rows and 549 current canonical workbook rows were loaded.
- Canonical workbook was not modified.

Overall metrics:

| Model | Matches | Log loss | Brier | 1X2 accuracy | Exact score | Top-3 | Within one goal |
|---|---:|---:|---:|---:|---:|---:|---:|
| Form | 481 | 1.188187 | 0.700428 | 44.28% | 8.32% | 24.53% | 49.69% |
| XG — rolling 30-day lag | 424 | 1.083658 | 0.655171 | 45.05% | 10.14% | 26.18% | 55.19% |
| Harman50 | 416 | 1.077446 | 0.650813 | 45.67% | 9.38% | 26.68% | 57.45% |

Three chronological date-cluster windows, minimum 20 predictions per league/model:

| League | Window 1 XG/Harman | Window 2 XG/Harman | Window 3 XG/Harman |
|---|---:|---:|---:|
| Premier League | 26 | 31 | 32 |
| La Liga | 24 | 24 | 33 |
| Bundesliga | 22 | 27 | 29 |
| Serie A | 25 | 33 | 31 |
| Ligue 1 | 23 | 25 | 31 |

All three windows pass for Form, XG and Harman50.

Paired date-cluster bootstrap against Form:
- XG log-loss delta: -0.0750; 95% CI [-0.255926, 0.036038] — crosses zero; no clear paired evidence of improvement.
- Harman50 log-loss delta: -0.0896; 95% CI [-0.207997, -0.030073] — excludes zero; favorable to Harman50.
- Harman50 Brier CI [-0.063882, 0.000360] — crosses zero narrowly.
- No coefficients were changed and no model is promoted.

## 2. Static XGMind prior-only QA — PASS, separate variant

The static 2025/26 prior-only variant also passed all three date-cluster windows:
- Form: 510 targets.
- XG: 400 targets.
- Harman50: 400 targets.

It uses only completed 2025/26 XGMind xG for 2026/27 targets. It is a static prior, not a dynamic current-season xG model. Keep it as a separate research variant; do not blend it into the rolling 30-day track.

## 3. StrikerAPI whole-league by_match scope — estimate PASS, actual collection deferred

The correct no-team whole-league request is `get_shot_map` with `by_match=true`, not `include_shots=true`.
- Estimate-only requests succeeded for all five leagues.
- Estimated price: 10 credits per league; 50 credits for five actual coverage requests.
- Estimate-only spent 0 credits.
- The `by_match` response provides team/match rows, game IDs and shot coverage counts; it does not provide shot-level xG.
- Shot-level PIT xG still requires a game_id or team-filtered shot-map request. No actual by_match coverage or shot rows were collected in this run.
- The obsolete no-team `include_shots=true` collector was disabled to prevent invalid calls.

The provider documents `xg_point_in_time` as the earlier-seasons-only xG scale for backtests; ordinary `xg` is refitted and is not as-of. Raw StrikerAPI data cannot be redistributed and no league rights are granted. Account must remain open while a product uses the data.

## 4. Rights and production decision

XGMind's dataset-level CC BY 4.0 declaration and DOI are recorded. Its upstream raw-data providers are not itemized, so the upstream rights chain remains unverified. The 30-day lag has no record-level captured_at proof. Therefore:
- Rolling XGMind xG/Harman is a retrospective QA pass only.
- No commercial production model training/deployment is approved from this source yet.
- No coefficient changes or model promotion.
- Keep XGMind separate from StrikerAPI, PitchAPI, 11footy, OpenPlay, StatsBomb and legacy xGTables.

## 5. Rights-cleared prospective Form locks

Supabase audit verified a new batch of 39 immutable Form-only prospective locks:
- Premier League 10.
- La Liga 10.
- Bundesliga 9.
- Serie A 10.
- Ligue 1 0.

All 39:
- have a valid record SHA-256;
- have the correct pre-kickoff timestamp ordering;
- reference two source snapshots;
- match both persisted source snapshots by endpoint, identity, retrieval timestamp and payload SHA-256;
- have two matching rights-audit rows.

The 10 source snapshots (five StrikerAPI `list_games` and five OpenFootball result snapshots) each returned HTTP 200 and passed recomputed SHA-256 verification. Rights-audit table contains 39 `CLEARED_STRIKERAPI` and 39 `CLEARED_CC0` rows.

The first ingest attempt returned a stale rights-status enum error after rows had been persisted. The Edge Function was corrected to use the database-approved enum values and deployed as version 9; repository source is synchronized. No existing rows were updated.

Phase 1 requires at least 100 genuine prospective locks. Current qualifying total is 39/100; 61 remain, and Ligue 1 is not represented yet. The older 390 Form-only locks do not count because their original source snapshot contents are not persisted and cannot be independently verified. PitchAPI predicted-lineup records do not count as confirmed or rights-cleared forecast locks.

Current StrikerAPI credit balance after the one-time recovery: 27 credits. The workflow's 30-credit reserve is restored and the scheduled collection is monthly; no further provider calls should occur until quota replenishment.

## 6. Remaining Phase 1 blockers

1. Accumulate at least 61 more rights-cleared prospective immutable locks, including Ligue 1.
2. Preserve source snapshot content, hashes and pre-kickoff timestamps for every new lock.
3. Obtain written confirmation of XGMind upstream rights, or use an alternative rights-cleared PIT source.
4. Keep confirmed XI, probable XI, squad absence and injury reasons separate. Current lineup/absence evidence is not sufficient to claim injury coverage.
5. Repeat final Phase 1 audit only after all lock, source-rights and model-window gates pass.

No Phase 2/3 work is opened by this report.
