# V170 — Phase 1 model-window and xG-history blocker audit

Date: 2026-12-17  
Status: Phase 1 OPEN / HOLD. Phase 2 remains closed.

## 1. Form historical coverage now passes

A runner-local QA copy was built from:
- The canonical 2026/27 workbook (SHA-256 verified before and after; never modified).
- 20 Bundesliga results verified by exact OpenLigaDB/ESPN fixture and score match.
- 1,638 OpenFootball CC0 2025/26 historical results involving teams present in the 2026/27 workbook. The remaining 114 of 1,752 historical results involved no current-season target team and were not appended.

Only 2026/27 rows were evaluation targets. Prior-season results were retained solely as earlier Form history. No xG values were filled into historical rows.

Form model counts by chronological date-cluster window:

| League | Window 1 | Window 2 | Window 3 |
|---|---:|---:|---:|
| Premier League | 30 | 34 | 32 |
| La Liga | 36 | 36 | 37 |
| Bundesliga | 30 | 32 | 30 |
| Serie A | 35 | 33 | 31 |
| Ligue 1 | 26 | 28 | 31 |

All are at least 20. Same-day match clusters were not split. Form's three-window historical coverage gate is now PASS.

## 2. Existing xG and Harman models still fail the independent window gate

The same evaluation date windows show:

| League | Window 1 xG/Harman | Window 2 xG/Harman | Window 3 xG/Harman |
|---|---:|---:|---:|
| Premier League | 1 | 25 | 32 |
| La Liga | 1 | 36 | 37 |
| Bundesliga | 3 | 32 | 16 |
| Serie A | 1 | 33 | 31 |
| Ligue 1 | 1 | 20 | 31 |

The first window has almost no xG/Harman predictions because there is no verified prior-season xG history in the canonical source track. Bundesliga also has only 16 xG/Harman predictions in window 3. Therefore:
- Form window coverage: PASS.
- xG window coverage: FAIL.
- Harman50 window coverage: FAIL.
- Overall historical window gate: FAIL / HOLD.

Overall 2026/27 target metrics in the QA copy:
- Form: 481 matches, log-loss 1.188187, Brier 0.700428, 1X2 accuracy 44.28%, exact score 8.32%, top-3 24.53%, within-one-goal 49.69%.
- xG: 300 matches, log-loss 1.073151, Brier 0.647825, 1X2 accuracy 46.00%, exact score 7.67%, top-3 26.33%, within-one-goal 58.00%.
- Harman50: 300 matches, log-loss 1.081732, Brier 0.649390, 1X2 accuracy 48.00%, exact score 8.67%, top-3 26.00%, within-one-goal 60.33%.

These overall metrics do not override the failed per-window gates. No coefficients changed and no model is promoted.

## 3. StrikerAPI 2025/26 team-stats probe is quarantined

A private probe made one `get_team_stats` call per league for season 2025, `last=5`, at 5 credits per league (26 credits including one data-status call). It returned 96 clubs in total:
- Premier League 20/20 teams with xG for and against.
- La Liga 20/20.
- Bundesliga 18/18.
- Serie A 20/20.
- Ligue 1 18/18.

The provider's own response method explicitly states that these are per-match averages over final matches in the season, **league and cup stages alike**. The snapshots therefore fail the model's league-only competition-scope requirement. They are stored privately with hashes but are quarantined; they must not be used to seed the league-only xG/Harman models. They are not shot-level PIT and not match-level observations.

The private lineup workflow also checked the credit balance and stopped after its one-credit status query; no lineup or availability payload was collected. The remaining balance was reported as 59 credits. The 300-credit reserve protected the PIT workflow.

## 4. Next xG-history solution under test

The next candidate is StrikerAPI `get_shot_map` with a season and league filter, no team filter, and `include_shots=true`. The endpoint returns shot-level `xg_point_in_time`, and supports season-level queries; response documentation caps the shot list at 2,000 and includes match IDs, dates and team IDs.

A no-payload `estimate_only` probe is being added for Bundesliga 2025/26 to determine whether the no-team query returns a league-wide shot set and what the provider will charge. If the query scope and PIT completeness are verified, the next step is a private, hash-checked season shot-map snapshot. If it returns only a coverage table or a truncated/non-league scope, do not use it.

No 2025/26 team-stats aggregate is substituted for league-only PIT. No xG values are inferred or mixed across providers.

## 5. Other Phase 1 gates

- Form-only prospective locks: 390 records; prior local SHA-256 audit passed 390/390. Snapshot-content audit remains separate.
- Result audits: append-only pipeline remains active.
- Probable XI and injury coverage: unresolved; absence-from-squad is not an injury diagnosis.
- Phase 1 remains OPEN / HOLD; Phase 2 stays closed.

No canonical workbook, model coefficients, forecast locks or audit rows were changed by this work.
