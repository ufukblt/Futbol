# V64 Database Schema Report — Phase 1

**Status: PARTIAL / HOLD.** SQLite schema and importer are implemented; full production population is not yet verified.

## 1. Additive migrations

| Migration | Scope |
|---|---|
| `001_v64_core_schema.sql` | Core competition, team, source, fixture, result, observation, xG, odds, lineup, availability, model, prediction, lock, audit and evaluation tables |
| `002_v64_team_player_referee_stats.sql` | Team statistics, player statistics and referee assignments |
| `002_v64_team_statistics_utc.sql` | UTC timestamp validation triggers |
| `003_v64_observation_source_record.sql` | Source record ID and source URL on match observations |
| `004_v64_source_record_provenance.sql` | Source record ID/URL, event/capture timestamps, license and validation fields across evidence tables |

The migration runner records applied migration names and SHA-256 checksums in `schema_migrations`, applies SQL files in sorted order, and rejects a checksum change for an already-applied migration. Existing legacy ledger rows with no checksum are upgraded by recording the current file digest; this does not retroactively prove their historical contents.

## 2. Tables and keys

- `leagues`, `seasons`, `teams`, `team_aliases`
- `source_registry`, `source_snapshots`
- `matches`, `match_observations`, `match_results`
- `team_statistics`, `player_statistics`, `referee_assignments`
- `xg_observations`, `odds_snapshots`, `lineups`, `player_availability`
- `model_versions`, `predictions`, `prediction_locks`, `prediction_audits`, `model_evaluations`
- `schema_migrations`

Tables use primary keys, foreign keys, unique constraints and source/snapshot references where appropriate. The team-stat table is a per-match, per-team source observation with nullable shot, corner, foul, card and possession metrics; player/referee tables are separate.

## 3. Canonical match identity

`canonical_match_id.py` creates a deterministic SHA-256 ID from:
- League ID.
- Season ID.
- Timezone-aware kickoff normalized to UTC.
- Canonical home-team ID.
- Canonical away-team ID.

Equivalent timestamps expressed with different offsets resolve to the same ID. Home/away direction is part of identity. Naive timestamps and same-team fixtures are rejected.

`import_normalized_data_to_sqlite.py` maps the normalized source `match_key` to this canonical ID. The source key remains an external join key and is not treated as the canonical ID. Team IDs are derived from the source- and league-scoped canonical alias registry; explicit source aliases are written to `team_aliases` with APPROVED status, while unlisted names remain CANDIDATE.

## 4. Data provenance and temporal rules

- Source ID, source record ID, source URL, source snapshot ID and SHA-256 are retained where available.
- Event time and capture time are distinct fields.
- License and validation states are explicit.
- Missing numeric observations remain NULL.
- UTC guards reject naive/non-UTC kickoff, snapshot, observation and team-stat timestamps in applicable tables.
- Prediction creation must precede kickoff and cannot use a source snapshot captured after prediction time.
- Lock creation must occur after prediction creation and before kickoff.
- Locked predictions and audit records are append-only.

## 5. Import, backup and restore

The normalized CSV importer:
- Requires a timezone-aware capture timestamp and valid source SHA-256.
- Skips missing provenance with explicit counters.
- Preserves nulls and source IDs.
- Is idempotent for the same fixture and evidence snapshot.
- Writes normalized team statistics into the separate team-stat table.
- Stores full-time and half-time score fields separately with source record, source URL, capture time, license and validation metadata where available.

The SQLite helper applies migrations, checks database integrity and provides backup/restore using the SQLite online backup API, temporary files, integrity checks and SHA-256 output.

## 6. Test coverage and limitations

Regression tests cover:
- Foreign-key rejection.
- Missing xG NULL preservation.
- Immutable prediction and lock records.
- Prediction/snapshot/kickoff chronology.
- Team/player/referee table existence.
- UTC timestamp guards.
- Migration application and idempotence.
- Backup/restore and corrupt backup rejection.
- Normalized CSV import, provenance preservation and idempotence.

These tests use controlled test databases. A full import of the persisted 1,752-fixture snapshot into a production database has not been verified. The 529-match canonical workbook remains a separately preserved Library artifact and has not been imported or modified in this Phase 1.


## Phase 1 engineering follow-up (2026-12-13)

- `team_statistics`, `player_statistics` and `referee_assignments` are defined in additive migration 002 with source/snapshot foreign keys and explicit evidence states.
- Added UTC guards for match kickoff, source snapshot capture, match observations, team statistics, result evidence, xG and odds evidence.
- Migration runner records per-file SHA-256 and rejects checksum drift; backup/restore verify SQLite integrity and foreign-key integrity.
- Backup/restore tests verify data round-trip, corruption rejection, migration idempotency and changed-migration checksum rejection.
- The canonical 529-match workbook is not imported into SQLite by this phase; schema readiness is not proof of full archive ingestion.

## Team history features

`team_match_history.py` builds last-5/last-10 overall and home/away venue windows, goals-for/goals-against and elapsed rest days. It rejects target cutoffs at/after kickoff, excludes later-captured observations and requires both goals from one source snapshot. Incomplete windows are NULL/incomplete, not imputed. The current Open-Matchday source is restricted; derived history is research-only until licensing is resolved.


## Phase 1 alias and import follow-up (2026-12-13)

- OpenFootball team IDs now resolve through the same versioned canonical crosswalk used by Open-Matchday and ESPN; the importer persists source team spellings in `team_aliases`.
- Import tests assert that `Man Utd` (Open-Matchday), `Manchester United FC` (OpenFootball) and `Manchester United` (ESPN) resolve to the same canonical team ID, and that source aliases are stored.
- The schema and import tests remain fixture-driven. A full 1,752-fixture production database load has not been run or promoted.
