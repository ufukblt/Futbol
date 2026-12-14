# V132 — Daily snapshot verification and additional source audit
Audit date: 2026-12-14 UTC
Status: PHASE 1 ACTIVE / HOLD — no production promotion

## 1. Daily snapshot workflow verification

- Current workflow file: `.github/workflows/daily-free-snapshot.yml`
- Current workflow blob SHA: `7db409073ebf7ffe2724bd135c60d87907dbf372`
- Schedule: `25 5,11,17,23 * * *` UTC.
- The latest scheduled run visible in GitHub Actions at audit time was run `49199261263`, started 2026-12-14 02:33:44 UTC, conclusion `success`. All collector, reconciliation, normalization, lineup/injury probe, quality report, audit and commit steps succeeded.
- This scheduled run predates the V129 public-data sanitization/hash-only workflow changes.
- The latest post-sanitization push-triggered run `49315318572` completed the `trigger_guard` successfully and intentionally skipped the `snapshot` job. This is expected for a push event and is not a full snapshot verification.
- No scheduled run after the sanitization workflow change was present in the queried run history at audit time. Therefore the new hash-only scheduled execution remains **UNVERIFIED**. Do not report it as fixed/verified until a genuine scheduled or manually dispatched full run completes.
- The workflow connector exposes read-only run inspection but no workflow-dispatch action in the available connected GitHub toolset; no fake trigger was attempted.

## 2. Big Balls Sports Data — conditional discovery candidate

Official soccer API documentation advertises:
- Five target leagues and 1,000 requests/day free (2,000 with GitHub).
- Match-level xG/statistics via `/v1/stored/matches/:id/stats`.
- Current odds via `/v1/matches/:id/odds`, and stored lineups via `/v1/stored/matches/:id/lineups`.
- The marketing page does not establish immutable odds history, opening/closing snapshots, or that xG/lineup observations are captured before kickoff.

Critical inconsistency:
- The injury page's indexed/current marketing copy claims top-five European soccer coverage.
- The rendered official injury page currently states NBA/NHL only and says other sports return unsupported/unknown.
- The official changelog says soccer absence rows existed for six leagues through fixtures dated 2026-08-30, but also explains these are **absence records**, not reliably classified injuries versus suspensions.
- This contradiction means the injury route is not eligible for use until authenticated five-league responses and field-level freshness are independently tested.

Rights and provenance:
- Public pages reviewed do not establish a sufficiently clear licence for model training, commercial use, betting-related use, or redistribution.
- Upstream data provenance and rights chain remain unknown.
- No API key is connected and no authenticated payload was obtained. Free quota is an advertised tier, not a verified response.
- Decision: `RIGHTS_UNVERIFIED`, `DOCS_CONFLICT_NO_API_KEY_NO_LIVE_VERIFICATION`. Discovery candidate only; no ingestion or model features.

Official references:
- https://bigballsdata.com/soccer-api
- https://bigballsdata.com/injuries-api
- https://bigballsdata.com/whats-new
- https://bigballsdata.com/docs/sports
- https://bigballsdata.com/docs/rate-limits
- https://bigballsdata.com/legal/terms

## 3. Football Charts — historical odds option, not free

- Free API: 200 requests/day, current and previous season, personal/research use with attribution; **does not include bookmaker odds**.
- Paid API Personal: €19/month or €49 one-off All-Seasons Pass; adds market-average closing odds, not bookmaker-specific opening/closing history.
- Separate odds archive: 2020/21–2025/26 per-bookmaker opening and closing odds; advertised 157,603 matches, 153,032 with prices; €29 per league or €199 for all leagues.
- The archive may be useful for historical market-baseline research, but it is not a free feed, and the archive description alone does not prove observation timestamps for genuine pre-kickoff locking.
- Terms distinguish personal/research use from commercial app/site/bot use; raw redistribution is not allowed under free/personal terms. Commercial/model-training scope needs written clarification before use.
- Decision: `CONDITIONAL_PAID_RESEARCH_ONLY`, `NOT_ACQUIRED_HISTORICAL_ARCHIVE`. Not added to free-source ingestion.

Official references:
- https://www.football-charts.com/developers
- https://www.football-charts.com/closing-odds
- https://www.football-charts.com/football-api-pricing

## 4. Decisions preserved

- No source is promoted to a production feature.
- Provider tracks remain independent; no cross-provider ID join without a documented crosswalk.
- No post-kickoff data enters pre-match features.
- Unknown or missing timestamps, rights, injury/suspension classifications and odds history remain UNKNOWN/UNVERIFIED.
- No coefficients changed; Form, xG and Harman remain separate.
- Phase 1 remains ACTIVE/HOLD. Phase 2/3 remain closed.

## 5. Next critical gates

1. Run a full scheduled/manual daily snapshot after V129 sanitization and verify no raw row-level data is committed.
2. Obtain written rights clarification and a real key for any new API candidate before ingestion.
3. Test five-league endpoint coverage, timestamps, freshness and canonical ID mapping from authenticated responses.
4. Obtain the canonical workbook into private `private-model-vault` and verify runner-side SHA-256 `20d12d701f64a0117461baedb4227410a090c152de518a07169cceed56e936d2`.
5. Keep 100 genuine prospective pre-kickoff locks and three untouched chronological validation windows as hard gates.
