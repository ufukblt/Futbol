# V71 — Phase 1 progress and exit-gate status
Date: 2026-12-13
Repository: `ufukblt/Futbol`
Supabase project: `lkxrcrwvcloqdlwyvbdv`

## Executive status

**Phase 1 is not closed yet.** The free live xG source is now verified and the end-to-end prospective-lock pipeline is operational. The remaining blockers are accumulation of at least 100 immutable pre-kickoff locks (20 per league across three chronological windows), prospective scoreline validation, and a tested durable restore procedure.

## Source decision

### Primary current-season source: PitchAPI Free

Selected as the best free live candidate among the researched providers.

- Official source: https://pitchapi.dev/
- Current/previous-season coverage and a free daily request allowance are documented by the provider.
- Provider terms permit model training and commercial use subject to the terms, but do **not** establish a licensed sportsbook/betting-operator integration feed. Do not market or distribute it as such.
- The API key is held only in GitHub Actions Secrets as `PITCHAPI_API_KEY`; no key is committed to the repository.
- Raw provider payloads remain temporary/private and are not committed to GitHub.

### Separate historical sources

- XGMind public archive: 7,601 historical rows, CC BY 4.0; historical benchmark only, not a live feed.
- OpenPlay: CC BY 4.0 historical candidate, but upstream download endpoints returned 404; no production import.
- 11footy: CC BY-NC 4.0; not suitable for commercial use without separate rights.
- Understat: research-only until official API and commercial rights are established.
- StrikerAPI: optional challenger; free credit allowance is too limited to replace the primary five-league feed.

### Legacy workbook provenance correction

The 529-match canonical workbook's `xG_Kaynak_Kapsam` sheet identifies its xG source as **Sportmonks xGTables v1 CSV**, not XGMind. Rights for that exported file are unverified. It is now registered as `legacy_private_only_rights_unverified` and is not blended into the new PitchAPI-only series.

## Verified live-data results

Latest successful end-to-end workflow:

- Run: https://github.com/ufukblt/Futbol/actions/runs/49140646542
- Supabase ingestion run: 9
- Matches seen: 404
- Normalized and ingested: 394
- Rejected: 10, all because the shot schema was unavailable; rejected rows were not filled with zero xG.
- Active table: `public.pitchapi_match_xg`
- 394/394 have complete home/away shot xG.
- 394/394 have complete npxG classification.
- 394/394 have complete final scores.
- League rows: Premier League 87, La Liga 81, Bundesliga 70, Serie A 86, Ligue 1 70.
- Team/venue feature table: 194 rows across all five leagues; all 194 have at least three npxG-eligible matches.
- Point-in-time SQL functions for xG and npxG were tested. The as-of functions require completed matches strictly before kickoff and source observation no later than the requested cutoff.

## Upcoming fixture reconciliation and model draft

Latest verified run:

- 55 upcoming fixtures reconciled across ESPN/Open-Matchday and exact PitchAPI team IDs.
- 3 team-name mappings remained unresolved in that run. A final exact alias crosswalk for Union Berlin, Inter and Marseille has since been added and unit-tested; the next scheduled live run must verify the new zero-unresolved result.
- 104 team/venue feature rows produced for the upcoming slate.
- 55 PitchAPI xG inputs eligible.
- 55 independent Form, PitchAPI xG and Harman50 draft tracks generated.
- 42 forecasts met the complete readiness gate.

The model tracks remain separate. The new forecast model uses PitchAPI match-summary goals for Form and PitchAPI shot xG for the xG track; it does not blend Sportmonks workbook xG, XGMind, Understat or other providers.

## Immutable prospective locks and post-match audit

Created and deployed:

- `public.football_forecast_locks`: RLS-protected, append-only/immutable lock records.
- `public.football_forecast_audits`: RLS-protected, append-only post-match audit records.
- `football-forecast-lock-ingest`: GitHub OIDC-restricted ingest function.
- `football-forecast-audit-ingest`: GitHub OIDC-restricted audit function.
- SQL audit routine matches completed PitchAPI results to locked fixtures by exact provider IDs and kickoff time; legacy name-only locks use exact team-name matching only.

Latest verified lock result:

- 8 immutable locks stored.
- League distribution: Bundesliga 1, La Liga 2, Premier League 2, Serie A 3, Ligue 1 0.
- Lock horizon: 48 hours before kickoff.
- Model version: `pitchapi-free-form-xg-harman50-v1`.
- Post-match audits created: 0, because none of the locked matches had completed when the workflow ran.

These are real pre-kickoff locks, not mocked CI fixtures. The lock count is still far below the required 100 and the per-league minimum is not met.

## Historical validation status

- The previous 385-match retrospective three-window audit remains insufficient: its first window fails minimum per-league sample coverage, and xG's paired confidence intervals did not establish superiority over Form.
- The new PitchAPI 60-day backfill was captured after the matches. The model engine correctly reports `NOT_EVALUATED_NO_HISTORICAL_POINT_IN_TIME_CAPTURE`; it must not be used to claim historical pre-match performance.
- Exact score, top-3/top-5, within-one-goal, scoreline NLL, 1X2 and calibration performance must be measured on immutable prospective locks after outcomes become available.
- No model is promoted based on these early results.

## Remaining Phase 1 exit gates

1. Accumulate at least 100 prospective locks, with at least 20 from each of the five leagues.
2. Cover at least three untouched chronological windows and preserve each lock's pre-kickoff cutoff, model version and source hashes.
3. Complete post-match audits for those locks and calculate exact-score, top-3, top-5, within-one-goal, scoreline NLL, Brier, 1X2 log loss/accuracy, goal MAE and calibration.
4. Keep Form, PitchAPI xG and Harman50 comparisons separate; do not promote a blend unless the prospective evaluation demonstrates incremental value.
5. Complete private durable backup and a successful restore test.
6. Verify the final team alias crosswalk in the next scheduled live run; keep any remaining unresolved fixtures explicitly missing.

**No Phase 2/3 promotion or model-production claim until these gates pass.**
