# V154 — 11footy freshness, xG missingness and temporal-leakage disposition
Audit date: 2026-12-14
Phase 1: ACTIVE / HOLD

## 1. Freshness result
The checksum-verified 11footy release is `11footy-2026-11-10`, published 2026-11-11, with all five databases reporting `built_at=2026-11-10T12:21:18Z`. At this audit date the snapshot is 34 days old. The latest normal shot-event match date is 2026-11-08 (36 days old); the latest normal xG-bearing match date is 2026-10-31 (44 days old).

Decision: FAIL for current-season live/pre-match use. Retain only as a frozen historical QA candidate subject to its non-commercial licence.

## 2. Current-season xG missingness
The V153 audit counted 500 legitimate played 2026/27 matches with shot rows, but only 430 legitimate played matches with xG-bearing shot rows. Match-level xG coverage is therefore 430/500 = 86.0%; 70/500 matches (14.0%) lack complete match xG.

| League | Played matches with shots | Matches with xG | Missing xG matches | Coverage |
|---|---:|---:|---:|---:|
| Premier League | 100 | 88 | 12 | 88.0% |
| La Liga | 119 | 104 | 15 | 87.4% |
| Bundesliga | 81 | 70 | 11 | 86.4% |
| Serie A | 110 | 93 | 17 | 84.5% |
| Ligue 1 | 90 | 75 | 15 | 83.3% |
| **Total** | **500** | **430** | **70** | **86.0%** |

Missing xG remains NULL/UNKNOWN. Do not fill with zero, infer from score, or substitute another provider's xG. Keep the 11footy xG model namespace separate from XGMind, PitchAPI, StrikerAPI, OpenPlay, Understat and StatsBomb.

## 3. Temporal leakage and anomaly disposition
- 11footy shot and match xG records are post-match outcomes. They cannot be used as same-match pre-kickoff forecast features, regardless of the event timestamp fields.
- A future-scheduled Ligue 1 fixture (PSG–Rennes, match ID 73744, scheduled 2027-03-06T20:00:00Z) contains 27 shot rows and 27 xG rows in the snapshot. Quarantine the fixture and all its shot/xG records. Do not count it as a played match or use it in training/backtesting until the publisher explains/corrects the anomaly.
- For any later historical QA, require fixture status=final, actual kickoff <= audit cutoff, event timestamps consistent with match chronology, and no future-dated events. This does not make those records eligible as pre-match features.

## 4. Rights gate
The repository licence is CC BY-NC 4.0. No commercial-use permission is inferred, and the licence does not independently clarify betting-model/training use. Keep raw data out of public model storage and production/betting outputs. Use only for isolated non-commercial QA unless written permission clarifies the intended use.

## 5. StrikerAPI real-connection status
The repository contains a private five-league PIT probe, but the latest documented status says the probe had not been live-dispatched. The latest 100 visible Actions runs contain no StrikerAPI probe run. Therefore no real API-key authentication, live five-league freshness response, or live PIT xG response is proven yet.

The existing full PIT probe can consume up to 425 credits (5 freshness + 20 schedule + 400 shot-event credits). Do not run that full probe as the first live check. A separate low-cost smoke workflow is added in `.github/workflows/private-strikerapi-smoke.yml`; it caps the run at 65 credits: five freshness calls, five exact league-stage schedule calls, and at most five shot-event calls. It reports only freshness and xG completeness counts; raw payloads and xG values are not published.

The workflow still requires a manual GitHub Actions dispatch and the existing `STRIKERAPI_API_KEY` repository secret. This GitHub connection exposes read operations but no workflow-dispatch action, so this audit does not claim that the workflow was executed. No API key or secret was read or printed.

Important PIT distinction: StrikerAPI documents `xg_point_in_time` as a model fitted only on earlier league seasons, so it avoids fitting a season's shots with that season's own goals or later seasons. It does **not** provide historical record-revision snapshots: event/box-score rows refresh daily, are refetched for roughly 1.5 days after full time, and the prior version/revision ID is not retained. Therefore the field is acceptable for a live upcoming-fixture feature only when the actual API response is captured before that fixture's cutoff; it is not sufficient by itself to reconstruct what the API knew at an arbitrary historical forecast date. Keep response observation timestamps and SHA-256 hashes, and never backfill historical forecast locks from today's response.

## 6. Phase 1 decision
- 11footy binary/schema/checksum: PASS.
- 11footy freshness for current-season use: FAIL.
- 11footy current-season match xG completeness: PARTIAL (86.0% of played matches with shot rows).
- 11footy future-dated anomaly: QUARANTINED.
- 11footy same-match pre-kickoff feature use: PROHIBITED.
- 11footy commercial/betting use: NOT APPROVED.
- StrikerAPI implementation and mocked tests: PREPARED.
- StrikerAPI real API connection: NOT VERIFIED; low-cost smoke workflow awaits manual dispatch.

Phase 1 remains OPEN / HOLD. No provider is promoted, no missing field is imputed, and no model coefficient is changed.
