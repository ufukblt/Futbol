# V64 Database Schema Report — Phase 1

**Status: Schema and full normalized snapshot import tested; persistent production deployment remains open.**

## 1. Additive migrations

| Migration | Scope |
|---|---|
| `001_v64_core_schema.sql` | Core competition, team, source, fixture, result, observation, xG, odds, lineup, availability, model, prediction, lock, audit and evaluation tables |
| `002_v64_team_player_referee_stats.sql` | Team statistics, player statistics and referee assignments |
| `005_v64_utc_timestamp_guards.sql` | UTC timestamp validation triggers for fixtures, snapshots, observations and team statistics |
| `006_v64_relational_integrity_guards.sql` | League-season-team consistency, team participation and source-snapshot/source-ID matching |
| `007_v64_internal_row_identity.sql` | Separate internal row IDs from provider-native source record IDs; preserve source-record lists for aggregate evidence |
| `008_v64_participant_timestamp_guards.sql` | UTC timestamp guards for player statistics, referee assignments, lineups and player availability |
| `003_v64_observation_source_record.sql` | Source record ID and source URL on match observations |
| `004_v64_source_record_provenance.sql` | Source record provenance, event/capture timestamps, license and validation fields |

The migration runner records migration names and SHA-256 checksums in `schema_migrations`, applies SQL files in sorted order, rejects checksum drift and upgrades older ledgers with a nullable checksum column.

## 2. Tables and keys

- `leagues`, `seasons`, `teams`, `team_aliases`
- `source_registry`, `source_snapshots`
- `matches`, `match_observations`, `match_results`
- `team_statistics`, `player_statistics`, `referee_assignments`
- `xg_observations`, `odds_snapshots`, `lineups`, `player_availability`
- `model_versions`, `predictions`, `prediction_locks`, `prediction_audits`, `model_evaluations`
- `schema_migrations`

Evidence tables preserve source identity and snapshot linkage. Team statistics are stored separately from player and referee records.

## 3. Canonical match identity

`canonical_match_id.py` creates deterministic SHA-256 IDs from league, season, timezone-normalized kickoff, canonical home-team ID and canonical away-team ID. Equivalent timezone offsets normalize to the same ID; home/away direction is part of identity; naive timestamps and same-team fixtures are rejected.

The normalized importer maps the source's external `match_key` to the canonical match ID. It does not use the external key as the canonical ID.

## 4. Data provenance and temporal rules

- Source ID, source record ID, source URL, source snapshot ID and SHA-256 are retained where available.
- Event time and capture time are distinct.
- License and validation states are explicit.
- Missing numeric observations remain NULL.
- UTC guards reject naive/non-UTC kickoff, snapshot, observation, result, xG, odds, team-stat, player-stat, referee, lineup and player-availability timestamps in applicable tables.
- Prediction creation must precede kickoff and cannot use a source snapshot captured after prediction time.
- Lock creation must occur after prediction creation and before kickoff.
- Locked predictions and audit records are append-only.

## 5. Full normalized snapshot import evidence

The regression test `test_import_real_normalized_snapshot.py` imported the persisted **1,752-fixture** normalized snapshot into a temporary SQLite database:
- Fixtures seen: 1,752.
- Fixtures imported: 1,752.
- Database integrity: OK.
- Orphan league foreign keys: 0.
- Match observations, match results and team statistics: populated.
- Foreign-key check: no violations.

This is a full snapshot integration test, not a persistent production database deployment.

## 6. Backup and restore

The SQLite helper supports sequential migrations, integrity verification, backup via SQLite online backup API, restore through temporary files, SHA-256 output and corrupt-backup rejection. Backup/restore unit tests pass. A production archive backup/restore drill remains open.

## 7. Phase 1 conclusion

- Schema and migrations: **PASS IN TESTS**.
- Full 1,752-fixture normalized snapshot import: **PASS IN TEMPORARY TEST DATABASE**.
- Backup/restore: **PASS IN UNIT TESTS**.
- Persistent production database and operational backup schedule: **NOT YET DEPLOYED**.

## Full normalized snapshot import evidence (2026-12-13)

The PR CI run `49041530634` imported the persisted normalized snapshot into a temporary SQLite database and passed all assertions:

- Fixtures: 1,752 seen / 1,752 imported.
- Observations: 11,126 seen; 10,946 imported; 180 skipped because required source SHA-256 or timezone-aware capture provenance was absent.
- Results: 661 imported.
- Team-stat rows: 1,312 imported.
- Unmapped leagues: 0.
- SQLite integrity: `ok`; foreign-key check: empty.
- No xG, lineup, injury or odds values were invented. The test asserts missing xG remains absent.

This proves the normalized snapshot importer works on the persisted 1,752-fixture dataset in CI. It does not mean a durable production database has been deployed or committed.


## Superseding final migration and import evidence — 2026-12-13

The current migration set is additive and ordered:

1. `001_v64_core_schema.sql` — core league, season, team, source, match, results, observations, model, prediction, lock and audit entities.
2. `002_v64_team_player_referee_stats.sql` — team/player statistics and referee assignments.
3. `003_v64_observation_source_record.sql` — observation source record ID and source URL.
4. `004_v64_source_record_provenance.sql` — provenance metadata for evidence tables.
5. `005_v64_utc_timestamp_guards.sql` — UTC timestamp enforcement triggers.

The migration runner records a SHA-256 checksum per migration, rejects checksum drift for an already-applied migration, enables foreign keys, runs integrity and foreign-key checks, and supports legacy migration-ledger upgrade. This supersedes the earlier “checksums not enforced” intermediate note.

Latest full-snapshot CI import evidence:
- 1,752 fixtures seen and imported.
- 10,946 observations imported; 180 skipped because required provenance was missing/invalid (not imputed).
- 661 match results and 1,312 team-stat rows imported.
- 0 unmapped leagues; SQLite integrity OK; foreign-key check clean.
- Backup/restore and corruption-rejection unit tests passed.

Latest CI: 167 Python regression tests passed. This is a temporary integration database test, not a persistent production database or operational backup drill. Persistent deployment, scheduled backups and restore rehearsal remain open.


## Full normalized snapshot import evidence

CI run https://github.com/ufukblt/Futbol/actions/runs/49041141450 passed the real persisted five-league import test: 1,752/1,752 fixtures; 10,946 of 11,126 observation rows imported; 180 skipped for source hash or timezone-aware capture provenance gaps; 661 result rows; 1,312 team-stat rows; 0 unmapped leagues; SQLite integrity and foreign-key checks OK. This test uses a temporary SQLite database and does not alter the Library 529-match workbook.


## Migration sequencing and checksum verification

The UTC guard migration is sequenced as `005_v64_utc_timestamp_guards.sql` to avoid duplicate migration sequence numbers. It adds triggers only; the team-statistics tables remain in migration 002. The migration runner rejects changed contents for an already applied migration when its checksum is present. Existing workbook and historical archives are not rewritten.


## Superseding latest CI import result — 2026-12-13

The latest strict import run [49041530634](https://github.com/ufukblt/Futbol/actions/runs/49041530634) supersedes earlier partial-import totals:

- 1,752 fixtures seen and imported.
- 12,440 observations seen and imported; 0 skipped for missing provenance.
- 661 match-result rows imported.
- 1,312 team-stat rows imported.
- 0 unmapped leagues.
- SQLite integrity check `ok`; foreign-key check returned no violations.
- The database was created under a temporary CI directory and discarded after tests. Persistent production deployment, scheduled backups and a production restore rehearsal remain OPEN.

The run also passed 167 Python regression tests. This proves the importer and schema integration against the persisted normalized snapshot; it does not establish commercial license clearance or production availability.


## Superseding latest PR CI evidence — 2026-12-13

Latest verified PR head: bdb914495894e81aae77fe96bbbed8efebff5579.

- Python regression + strict snapshot QA: [run 49041397884](https://github.com/ufukblt/Futbol/actions/runs/49041397884) — 168 tests passed; strict reconciliation/normalized QA passed.
- Source collector suite: [run 49041397869](https://github.com/ufukblt/Futbol/actions/runs/49041397869) — 31 tests passed.
- Strict Open-Matchday↔ESPN fixture identity joins: 90 (PL 27, La Liga 19, Bundesliga 17, Serie A 19, Ligue 1 8); both snapshots FRESH; kickoff tolerance <=15 minutes.
- Normalized snapshot: 1,752 fixtures; 12,440 observations; 0 orphan rows; 0 invalid/missing timestamps; 165 source-quality groups.
- Full temporary SQLite import: 1,752/1,752 fixtures; 12,440/12,440 observations; 661 match-result rows; 1,312 team-stat rows; 0 skipped observations; 0 unmapped leagues; SQLite integrity and foreign-key checks passed.

This supersedes the earlier intermediate CI import result of 10,946/11,126 observations with 180 provenance skips. The latest adapter snapshot now preserves provenance for all 12,440 imported observations. The 529-match Library workbook remains separate and unmodified.



## Final superseding import and regression evidence — V64 head 4658a5baee1ec7a7a2d8cbc0335932d36ce52970

- [CI run 49041530634](https://github.com/ufukblt/Futbol/actions/runs/49041530634): 177 regression/integration tests passed.
- Full normalized snapshot import into a temporary SQLite database: 1,752 fixtures, 12,440 observations, 661 result records, 1,312 team-stat rows; 0 skipped observations, 0 unmapped leagues; SQLite integrity OK and foreign-key check clean.
- The earlier 10,946 imported / 180 skipped result was an intermediate adapter run and is superseded.
- The CI database is temporary. No persistent production DB, scheduled production backup or production restore rehearsal has been deployed.
- Canonical 529-match workbook was independently audited read-only and not imported/modified by this CI test.


## Final verified CI checkpoint — 2026-12-13

- PR run: https://github.com/ufukblt/Futbol/actions/runs/49041646586 (commit cb02b50506d88fc6149d8eeeb1e857a7b7ea8e5b): **177 Python tests passed**, strict snapshot reconciliation and normalized QA passed.
- Source collector run: https://github.com/ufukblt/Futbol/actions/runs/49041646580: **31 tests passed**.
- Real SQLite snapshot import: 1,752/1,752 fixtures; 12,440/12,440 observations; 661 results; 1,312 team-stat rows; 0 skipped; 0 unmapped leagues; integrity and foreign-key checks clean.
- Strict Open-Matchday↔ESPN identity/kickoff joins: 90 (PL 27, La Liga 19, Bundesliga 17, Serie A 19, Ligue 1 8); both snapshots FRESH; <=15-minute kickoff delta.

This is the latest completed passing PR checkpoint at the time of this report. Any newer branch head still requires its own completed CI run before merge.


## Latest provenance and temporal integrity checkpoint — 2026-12-13

- Current verified PR head: `cb02b50506d88fc6149d8eeeb1e857a7b7ea8e5b`.
- CI: 177 Python tests and 31 source collector tests passed.
- Full adapter import: 1,752 fixtures, 12,440 observations, 661 results and 1,312 team-stat rows; no missing-provenance skips, no unmapped leagues, SQLite integrity OK and no foreign-key violations.
- Provider-native IDs are not fabricated from internal hashes. Where the provider supplies no record ID, `source_record_id` remains NULL; deterministic `internal_row_id` remains separate. Aggregate score rows retain contributing source IDs in `source_record_ids_json` and only claim a single provider ID when all score components share that ID.
- Migrations 006–008 add competition/source relational guards, internal row identity and remaining participant timestamp guards. Applied migration checksum drift is rejected.


## Latest superseding full import evidence — 2026-12-13 00:05 UTC

- [Python regression and full snapshot import run 49043648607](https://github.com/ufukblt/Futbol/actions/runs/49043648607): **180 tests passed**.
- [Source collector regression run 49043648648](https://github.com/ufukblt/Futbol/actions/runs/49043648648): **31 tests passed**.
- Temporary SQLite import: 1,752 fixtures; 12,398/12,398 observations; 661 match-result rows; 1,312 team-stat rows; zero provenance skips; zero unmapped leagues; integrity OK; no FK violations.
- This supersedes the earlier 12,440-observation generated CI snapshot; the latest persisted-source run produced 12,398 rows. Both runs retained every emitted observation with no provenance skips.
- UTC timestamp guards include migrations 005 and 008; relational/source integrity guards include migration 006; internal/provider identity separation is migration 007.


## Restore digest verification — 2026-12-13

- `restore_database` now accepts an optional `expected_sha256` and validates the backup bytes before opening/restoring them. Malformed digests and mismatched but otherwise valid SQLite files fail closed before a destination is created.
- The backup/restore round-trip test now supplies the digest returned by `backup_database`; new tests cover digest mismatch and malformed digest rejection.
- This strengthens the restore primitive but does not constitute an operational restore rehearsal. The expected digest still needs to be stored separately from the backup in a protected manifest/location. Persistent deployment and scheduled backup operations remain OPEN.
