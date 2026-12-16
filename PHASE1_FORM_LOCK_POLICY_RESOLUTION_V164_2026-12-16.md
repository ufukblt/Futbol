# Phase 1 — Form-only lock policy resolution and Gate A integrity (V164)

Date: 2026-12-16  
Repository: `ufukblt/Futbol`  
Status: Form-only prospective lock count and structural integrity gates PASS; Phase 1 overall remains OPEN / HOLD.

## 1. Resolve the 48-hour ambiguity

The 48-hour kickoff limit is **not a global requirement for every forecast lock**.

### Form-only path
- `create_prospective_locks.py` has no `max_hours_to_kickoff` or 48-hour cutoff.
- It requires timestamped Open-Matchday/ESPN manifests no older than 12 hours, strict prior-date history, fresh team history, and a cutoff before kickoff.
- The active `form-forecast-lock-ingest` Edge Function enforces:
  - `input_cutoff <= created_at <= locked_at < kickoff`;
  - lock submission no more than 24 hours old;
  - at least three source snapshot IDs;
  - Form prediction valid;
  - xG and Harman explicitly null;
  - same-day history explicitly excluded.
- It does not impose a maximum number of hours between lock and kickoff.

### PitchAPI full-model path
- `create_pitchapi_prospective_locks.py` defaults to a 48-hour window and refuses a configured maximum above 48 hours.
- The active `football-forecast-lock-ingest` Edge Function independently enforces `0 < hours_to_kickoff <= 48` and requires Form, xG and Harman predictions.
- This 48-hour restriction applies to PitchAPI full-model locks, not to the separate Form-only working core.

Therefore, Form-only locks made more than 48 hours before kickoff must not be discarded or relabelled. The two lock populations remain separate.

## 2. Read-only live database snapshot

Query target: `public.football_forecast_locks`.

| League | Form-only locks | Distinct Form fixtures | Within 48h |
|---|---:|---:|---:|
| Bundesliga | 72 | 72 | 0 |
| La Liga | 79 | 79 | 1 |
| Ligue 1 | 47 | 47 | 0 |
| Premier League | 101 | 101 | 1 |
| Serie A | 91 | 91 | 1 |
| **Total Form-only** | **390** | **390** | **3** |

Every league exceeds the 20-distinct-fixture minimum. The Form-only path therefore exceeds the 100-lock count target: 390 unique Form fixtures.

Separate PitchAPI full-model records:
- 9 rows / 9 distinct PitchAPI fixture IDs.
- League distribution: Bundesliga 1, La Liga 2, Ligue 1 1, Premier League 2, Serie A 3.
- All 9 are within the PitchAPI-specific 48-hour horizon.
- Three fixtures overlap with the Form-only population; across both model tracks there are 399 rows, 399 forecast IDs and 396 distinct fixture IDs.

## 3. Structural and integrity checks

All 390 Form-only database rows passed the following read-only checks:

- timestamp order: `input_cutoff <= created_at <= locked_at < kickoff` (390/390);
- 64-character lowercase SHA-256 field format (390/390);
- at least three source snapshot IDs (390/390);
- Form-only scope, same-day exclusion, and explicit null xG/Harman (390/390).

The public repository contains 390 lock JSON files plus `latest_run.json`. The daily workflow's local file verifier recomputed all 390 stored record hashes successfully (390/390; zero failures). The 9 PitchAPI database-only records are not included in that public file audit; their historic original hashes cannot be reconstructed from timestamp-normalized database rows.

### Database immutability and access

Read-only catalog inspection confirmed:

- RLS is enabled on `public.football_forecast_locks`.
- `anon` and `authenticated` have no SELECT or INSERT table privileges.
- `trg_forecast_locks_immutable` runs before UPDATE or DELETE and calls `prevent_forecast_lock_mutation()`, which raises an exception.
- No forecast lock or audit row was modified by this audit.

### Audit table immutability

The same read-only catalog check confirmed that `public.football_forecast_audits` has RLS enabled, no `anon` or `authenticated` SELECT/INSERT privileges, and a `BEFORE UPDATE OR DELETE` trigger (`trg_forecast_audits_immutable`) that raises an exception. Both forecast locks and post-match audits are append-only at the database layer.

## 4. Private workbook delivery

The private canonical workbook delivery path is operational:

- Daily workflow run: https://github.com/ufukblt/Futbol/actions/runs/49895954587
- GitHub OIDC -> Supabase `private-model-fetch` succeeded.
- Runner-side SHA-256 matched the approved canonical workbook hash:
  `20d12d701f64a0117461baedb4227410a090c152de518a07169cceed56e936d2`
- Workbook remained in runner temporary storage; it was not committed or uploaded as an artifact.
- The lock creation step created zero new rows because eligible fixtures were already locked; existing records were preserved.
- Local lock-file hash audit passed 390/390.

## 5. Outcome and remaining gates

Current post-match audit table: 8 rows for 8 distinct forecasts: 3 Form-only ESPN audits (La Liga, Premier League, Serie A; one each) plus 5 separate PitchAPI audits. The 3 Form audits were recovered by the 7-day ESPN scoreboard lookback, hash-verified locally, and ingested into Supabase through the new OIDC-protected append-only Form audit endpoint. This is not yet enough for three prospective outcome-evaluation windows.

The current 2026/27 canonical workbook still has 61 Bundesliga rows across 20 distinct dates; three non-split windows of at least 20 matches cannot be formed from that current-season sample. The separate 12-season OpenFootball cohort closes the historical **Form-only retrospective** gap, not the current-season xG/Harman validation gap.

### Gate decision

| Gate | Decision |
|---|---|
| Form-only prospective lock count (100 total; at least 20 per league) | PASS: 390 total; every league >=20 |
| Form-only timestamp/scope structure | PASS: 390/390 |
| Local immutable JSON hash recomputation | PASS: 390/390 |
| Private canonical workbook runner delivery and exact SHA | PASS |
| Database immutability and restricted table access | PASS |
| Prospective post-match outcome evaluation | OPEN: 5 audits |
| Current-season Bundesliga three-window validation | OPEN |
| PIT xG, source rights, and full xG/Harman track | OPEN |
| PitchAPI historic database-only hash reconstruction | OPEN; preserve rows, use forward verifier |
| Backup/restore acceptance test | OPEN |

No coefficients, canonical workbook rows, forecast locks, or audits were changed. Phase 1 remains OPEN / HOLD; Phase 2 remains closed.
