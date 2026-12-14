# V155 — StrikerAPI live smoke test result
Date: 2026-12-14
Repository: ufukblt/Futbol
Workflow run: 49358230002
Run URL: https://github.com/ufukblt/Futbol/actions/runs/49358230002
Workflow: private-strikerapi-smoke.yml
Trigger: workflow_dispatch
Job: smoke — completed / success

## Authentication
- STRIKERAPI_API_KEY was present in GitHub Actions secret context (masked in logs).
- Provider calls returned live responses. No key value is recorded here.
- The prior run 49357434090 had no key and made zero provider calls; it is superseded by this successful second run.

## Live results
Provider event-data status: fresh for all five league queries. Provider last_updated reported 2026-12-14T18:05:22.933Z.

| League | Fixture | Shot rows | Teams with complete xg_point_in_time |
|---|---|---:|---:|
| Premier League | FOUND | 34 | 2/2 |
| La Liga | FOUND | 36 | 2/2 |
| Bundesliga | FOUND | 28 | 2/2 |
| Serie A | FOUND | 26 | 2/2 |
| Ligue 1 | FOUND | 33 | 2/2 |
| Total | 5 sampled fixtures | 157 | 10/10 |

Interpretation:
- Live authentication and five-league event freshness: PASS.
- At least one completed fixture and shot-event response per league: PASS.
- In each sampled fixture, both teams had shot rows and every returned shot row for those teams contained xg_point_in_time: PASS.
- This is a five-fixture smoke sample, not a full-season xG coverage audit, not proof of historical revision snapshots, and not proof of pre-match probable XI availability.
- xg_point_in_time is a provider-model PIT field; retain strict observation timestamp and snapshot hash for every actual pre-match capture.

## Credits
- Script's conservative estimated cost: 65 credits.
- Last response header: 443 credits remaining.
- These two figures do not reconcile to a presumed 500-credit starting balance (57-credit observed difference). Do not silently treat the estimate as exact billing. Investigate provider credit accounting/headers before expanding the probe.
- No raw payload or xG values were published.

## Phase 1 decision
StrikerAPI real connection: VERIFIED for sampled five-league freshness and shot/PIT-xG field presence.
StrikerAPI broad coverage / historical depth / lineup availability / licence and model-training rights: NOT YET VERIFIED.
Phase 1 remains OPEN / HOLD. Do not promote as production-ready solely from this smoke test.
