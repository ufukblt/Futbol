# V65 — Source integration execution plan (2026-12-15)

## Decision
Keep Phase 1 OPEN. No model promotion and no provider blending. All provider observations remain source-separated, timestamped, hashed, and nullable.

## Provider selection and permitted role

| Provider | Intended role | Evidence | Decision |
|---|---|---|---|
| PitchAPI | Current-season shot-level xG, shots, events, lineups, team/player metrics | Official docs state 77 competitions, all five target leagues, current + previous season on free tier, 15,000 requests/day; terms updated 2026-12-11 permit commercial use, redistribution and derivatives | Primary technical candidate, NOT yet production-certified; third-party competition rights/provenance and real PIT must be audited |
| StrikerAPI | Independent lineup cross-check and selective odds/team-stat sampling | Official docs list five leagues, get_lineups at 5 credits/call, 500 free credits/month | Secondary sampler; do not map squad absence to injury; credit-budgeted |
| OpenPlay | Historical shot/event research and independent benchmark | 2014/15–2025/26; shot-level xG; all five leagues; snapshot, not live | Research-only until upstream provenance/rights independently cleared; no 2026/27 |
| 11footy | Independent research benchmark | Five leagues, shot-level xG and lineups; CC BY-NC 4.0 | Non-commercial research only; exclude commercial product/training |
| Sports Data Vault | Optional historical/current xG benchmark | Public dataset page shows 2026/27 and 2025/26 xG shots/team stats; free sample last 7 days; full archive paid | Do not depend on it for free persistent archive; validate provenance/terms before ingestion |
| Open-Matchday + ESPN | Fixtures/results cross-check | Existing collectors and reconciliation | Fixture/status only; not xG or confirmed lineup |

## Data isolation contract
- Canonical match identity is resolved by league + normalized home/away + UTC kickoff, with explicit source IDs retained independently.
- Never join providers on display name alone. Use exact competition IDs and reviewed team aliases.
- Store each raw response in private/ephemeral storage with source, endpoint, request parameters, request start/retrieval UTC, HTTP status, provider request ID, quota headers, SHA-256 and schema version.
- Preserve NULL/UNKNOWN/UNAVAILABLE/CONFLICT; never impute zero, no-injury, confirmed XI or missing xG.
- Do not average or overwrite provider values. Provider-specific normalized tables and coverage reports remain separate.
- No raw provider payloads, API keys, workbook, or secrets in the public repository/artifacts.
- No post-kickoff observations in pre-match model features. A final shot map is historical research only, not a pre-match snapshot.
- Forecast locks remain append-only; no rewriting historic locks.

## Execution order
1. Confirm secrets exist without printing them; run the private PitchAPI probe for a representative date range across all five leagues.
2. Run the StrikerAPI probe with a strict 100-credit cap, targeting only selected near-kickoff fixtures; record lineups and provider freshness.
3. Produce sanitized league × source × field coverage/freshness report. Report sample counts, missingness, conflicts, latency and hash verification.
4. Compare same-match PitchAPI and StrikerAPI fields independently; no provider fusion until semantics and identity match are proven.
5. Use OpenPlay/11footy only for historical research, after a written rights/provenance decision.
6. Rerun private-workbook chronological validation with indivisible date clusters; keep Phase 1 HOLD if any league/window is below 20 or if date-cluster boundaries make three windows infeasible.
7. Require >=100 genuine prospective locks (>=20 per league), source snapshots, no leakage, and full integrity/licensing gates before Phase 1 closure.

## Current blockers / honest status
- PitchAPI collector and private probe workflow exist in repository. A previous technical sample returned five-league events, shot maps and lineups, but the independent BSD probe returned no events; current coverage must be rerun and evidenced. No current-turn live probe was run.
- PitchAPI terms permit use of API-returned data but disclaim warranty; they do not grant third-party competition-data rights. Legal provenance remains a gate.
- StrikerAPI docs show a 500-credit/month free tier and 5-credit lineup calls. Existing private probe workflow exists; current-turn live probe not run.
- StrikerAPI availability endpoint is not a medical injury feed.
- OpenPlay is a static 2025/26 snapshot and its upstream provenance must be cleared; no 2026/27 live data.
- 11footy is CC BY-NC 4.0; excluded from commercial training/product.
- Sports Data Vault's free sample is only seven days; full archive is paid.
- No verified free automated injury feed covering all five leagues has been established.
- Latest date-cluster validation code passed 58 regression tests and 177 offline QA tests (commit cc2a16f5752821627c61e467bf02793ae37befc3), but the actual private workbook has not yet been rerun under the new partition.
- Phase 1 remains HOLD. Phase 2/3 remain blocked.

## Acceptance evidence required
- Private live probe reports for all five leagues, with endpoint-level counts and raw payload hashes verified before deletion.
- Rights/provenance record per source and intended use.
- Three chronological date-cluster windows with >=20 matches per league/window, or a documented insufficient-history failure.
- >=100 genuine prospective locks with >=20 per league and verifiable pre-kickoff timestamps.
- Leakage, regression, workbook integrity, lock integrity, and model-comparison reports.
