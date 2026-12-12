# V64 Database Schema Report — Phase 1

**Status: PARTIAL / HOLD.** SQLite schema is source-scoped and additive. No existing workbook/archive or model coefficients were modified.

| Table | Purpose | Key integrity |
|---|---|---|
| leagues | competition registry | PK league_id; unique display_name |
| seasons | league seasons | PK season_id; FK league_id; unique league+label |
| teams | canonical clubs | PK team_id; FK league_id; unique league+canonical name |
| team_aliases | source aliases | PK alias_id; FK team_id; unique source/team/name; approval status |
| source_registry | source and license registry | PK source_id; unique source_name; constrained license status |
| source_snapshots | source snapshot metadata | PK snapshot_id; FK source_id; SHA-256 check |
| matches | canonical fixtures | PK match_id; FKs league/season/home/away; unique league/season/kickoff/home/away |
| match_observations | source-scoped match facts | PK observation_id; FKs match/source/snapshot; event/capture/license/validation |
| team_statistics | source-scoped team-match stats | PK statistic_id; FKs team/match/source/snapshot; nullable value and event/capture/license/validation |
| match_results | full-time and half-time scores | composite PK match/source/snapshot; non-negative goals |
| xg_observations | match-level xG | PK xg_id; FKs match/source/snapshot; nullable xG |
| odds_snapshots | market selections and prices | PK odds_id; FKs match/source/snapshot; decimal odds > 1 |
| lineups | probable/confirmed lineups | PK lineup_id; FKs match/team/source/snapshot |
| player_availability | availability evidence | PK availability_id; FKs match/team and optional source/snapshot |
| model_versions | model metadata | PK model_version_id; unique family/version; artifact hash |
| predictions | prediction versions | PK prediction_id; FKs match/model; unique match/model/version |
| prediction_locks | immutable pre-kickoff locks | PK lock_id; unique prediction and lock hash |
| prediction_audits | post-match audit layer | PK audit_id; FK prediction; append-only triggers |
| model_evaluations | walk-forward/research metrics | PK evaluation_id; FK model; explicit evaluation type |

## Safeguards

- Provider records retain source/snapshot identity; missing numeric values are nullable.
- Prediction insertion fails if prediction is at/after kickoff or source snapshot is later than prediction.
- Lock insertion fails if lock is before prediction or at/after kickoff.
- Locked predictions, locks and audit rows have update/delete prevention triggers.
- Backup/restore helpers use SQLite online backup, integrity checks and SHA-256.

## Limitations

- team_statistics, player_statistics and referee_assignments are defined in additive migration 002; migration 004 adds source-record provenance fields; schema tests cover NULL preservation and FK rejection.
- Migration application is an initialization script, not yet a versioned multi-step migration ledger.
- SQLite foreign-key enforcement is connection-level; every application connection must enable PRAGMA foreign_keys=ON.
- Schema capability is implemented; full 1,752-fixture canonical database import has not been executed.

- A separate additive migration (002_v64_team_player_referee_stats.sql) defines team_statistics, player_statistics and referee_assignments with source/snapshot foreign keys, nullable metrics and status/license metadata.
- A separate UTC guard migration validates match kickoff, source snapshot, match observation and team-stat capture/event timestamps.


## Follow-up migration/provenance update

Migration 004 adds source_record_id and source_url plus event/capture timestamps, license status and validation status where applicable across match results, team/player statistics, referee assignments, xG, odds, lineups and availability. Regression tests assert these metadata columns exist. The 529-row canonical workbook has SHA-256 `20d12d701f64a0117461baedb4227410a090c152de518a07169cceed56e936d2`; its Mac_Duzeyi sheet has 529 rows, 0 duplicate league/date/home/away keys, 0 missing home/away xG rows and 0 negative xG rows. It was not modified.
