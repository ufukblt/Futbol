# Phase 1 Immutable Lock Qualification V66

Audit time: 2027-01-01 19:25 Europe/Istanbul
Supabase: `lkxrcrwvcloqdlwyvbdv`

## Live database facts

`public.football_forecast_locks`:
- 504 rows; 504 unique forecast IDs.
- 504/504 have locked_at_utc and input_cutoff_utc strictly earlier than kickoff.
- 0 duplicate forecast IDs.
- 0 record_sha256 values failing the 64-character lowercase hex format check.

Model counts:
- Form V1: 390.
- Form V2: 39.
- PitchAPI full Form+xG+Harman V1: 75.

## Rights qualification

The rights audit contains 2,088 rows because each lock is evaluated against multiple sources/feature dependencies. It has 78 INCLUDE decisions:
- 39 OpenFootball results decisions.
- 39 StrikerAPI list_games decisions.
These apply to the same 39 Form V2 forecast IDs. The eligible distinct-lock count is therefore **39**, not 78.

Form V2 eligible locks by league:
- Bundesliga: 9.
- La Liga: 10.
- Premier League: 10.
- Serie A: 10.
- Ligue 1: 0.

The 390 Form V1 locks remain excluded due canonical workbook row-level provenance, ESPN public endpoint rights and non-commercial Open-Matchday source restrictions. The 75 PitchAPI full-model locks are not rights-cleared. Six have explicit QUARANTINED integrity audit rows with reason FEATURE_HISTORY_CONTAINS_CONFLICTING_PITCHAPI_SNAPSHOT_HASHES; their locked record hashes still match the audit hash, but feature-history snapshot conflicts remain. Do not count or reactivate them.

## Model track eligibility

| Track | Eligible distinct locks | Decision |
|---|---:|---|
| Form-only | 39 | PARTIAL; four leagues only |
| xG-only | 0 | BLOCKED |
| Harman-only | 0 | BLOCKED |
| Combined Form+xG+Harman | 0 | BLOCKED |

The 100-lock gate is not met. The per-league 20-lock minimum is not met.

## Six individually inspected integrity-quarantined locks

All six rows have integrity_status=QUARANTINED, reason FEATURE_HISTORY_CONTAINS_CONFLICTING_PITCHAPI_SNAPSHOT_HASHES, and record_hash_matches=true. This means the stored lock hash matches its integrity audit, not that the feature source history is conflict-free.

| Forecast ID | League / match | Conflicting provider match IDs |
|---|---|---|
| pitchapi-free-eng-1-401878731 | Premier League — Tottenham Hotspur vs AFC Bournemouth | m_1f2vOY |
| pitchapi-free-eng-1-401879195 | Premier League — Manchester United vs Nottingham Forest | m_0KIY6O |
| pitchapi-free-esp-1-401882760 | La Liga — Osasuna vs Villarreal | m_2xAkEu |
| pitchapi-free-esp-1-401882762 | La Liga — Barcelona vs Real Sociedad | m_0ntmar; m_0fuQ35; m_4b9xEU; m_2xAkEu |
| pitchapi-free-esp-1-401882763 | La Liga — Deportivo A Coruña vs Real Madrid | m_4fVjJA |
| pitchapi-free-esp-1-401882772 | La Liga — Espanyol vs Celta Vigo | m_0ntmar; m_30eKwT; m_3iTvoj |

Audit timestamp for all six integrity rows: 2026-12-26 08:00:22 UTC (11:00:22 Istanbul). No lock or prediction was modified.

## Required handling

- Keep all existing lock rows immutable.
- Do not reinterpret pre-kickoff timestamps as rights clearance.
- Do not count audit rows as separate locks.
- Do not backfill or fabricate prospective locks.
- Only create new locks after source rights, canonical identity, timestamp, payload hash and feature provenance gates pass.
