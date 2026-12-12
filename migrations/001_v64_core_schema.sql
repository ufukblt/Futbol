-- V64 normalized evidence and prediction archive schema.
-- SQLite 3.35+. All provider values are source-scoped; missing values stay NULL.
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS leagues (
  league_id TEXT PRIMARY KEY,
  display_name TEXT NOT NULL UNIQUE,
  country_code TEXT NOT NULL,
  created_at_utc TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS seasons (
  season_id TEXT PRIMARY KEY,
  league_id TEXT NOT NULL REFERENCES leagues(league_id),
  season_label TEXT NOT NULL,
  UNIQUE(league_id, season_label)
);
CREATE TABLE IF NOT EXISTS teams (
  team_id TEXT PRIMARY KEY,
  league_id TEXT NOT NULL REFERENCES leagues(league_id),
  canonical_name TEXT NOT NULL,
  UNIQUE(league_id, canonical_name)
);
CREATE TABLE IF NOT EXISTS team_aliases (
  alias_id TEXT PRIMARY KEY,
  team_id TEXT NOT NULL REFERENCES teams(team_id),
  source_name TEXT NOT NULL,
  source_team_name TEXT NOT NULL,
  approval_status TEXT NOT NULL CHECK(approval_status IN ('APPROVED','CANDIDATE','REJECTED')),
  evidence_ref TEXT,
  created_at_utc TEXT NOT NULL,
  UNIQUE(source_name, team_id, source_team_name)
);
CREATE TABLE IF NOT EXISTS source_registry (
  source_id TEXT PRIMARY KEY,
  source_name TEXT NOT NULL UNIQUE,
  license_status TEXT NOT NULL CHECK(license_status IN ('OPEN','RESTRICTED','PRIVATE','UNKNOWN','BLOCKED')),
  permitted_use TEXT NOT NULL,
  terms_url TEXT,
  reviewed_at_utc TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS source_snapshots (
  snapshot_id TEXT PRIMARY KEY,
  source_id TEXT NOT NULL REFERENCES source_registry(source_id),
  captured_at_utc TEXT NOT NULL,
  published_at_utc TEXT,
  sha256 TEXT NOT NULL CHECK(length(sha256)=64),
  storage_uri TEXT,
  freshness_status TEXT NOT NULL CHECK(freshness_status IN ('FRESH','STALE','UNKNOWN','FUTURE','INELIGIBLE')),
  UNIQUE(source_id, sha256)
);
CREATE TABLE IF NOT EXISTS matches (
  match_id TEXT PRIMARY KEY,
  league_id TEXT NOT NULL REFERENCES leagues(league_id),
  season_id TEXT NOT NULL REFERENCES seasons(season_id),
  kickoff_utc TEXT NOT NULL,
  home_team_id TEXT NOT NULL REFERENCES teams(team_id),
  away_team_id TEXT NOT NULL REFERENCES teams(team_id),
  match_status TEXT NOT NULL,
  created_at_utc TEXT NOT NULL,
  CHECK(home_team_id <> away_team_id),
  UNIQUE(league_id, season_id, kickoff_utc, home_team_id, away_team_id)
);
CREATE TABLE IF NOT EXISTS match_observations (
  observation_id TEXT PRIMARY KEY,
  match_id TEXT NOT NULL REFERENCES matches(match_id),
  source_id TEXT NOT NULL REFERENCES source_registry(source_id),
  snapshot_id TEXT NOT NULL REFERENCES source_snapshots(snapshot_id),
  field_name TEXT NOT NULL,
  numeric_value REAL,
  text_value TEXT,
  event_at_utc TEXT,
  captured_at_utc TEXT NOT NULL,
  data_status TEXT NOT NULL CHECK(data_status IN ('VERIFIED','UNVERIFIED','MISSING','UNKNOWN','NOT_AVAILABLE','CONFLICT')),
  validation_status TEXT NOT NULL,
  license_status TEXT NOT NULL,
  CHECK(numeric_value IS NULL OR numeric_value = numeric_value)
);
CREATE INDEX IF NOT EXISTS idx_observations_match_field ON match_observations(match_id, field_name);
-- Team-level historical statistics are source-scoped and time-aware.
-- Values are nullable: missing statistics are never converted to zero.
CREATE TABLE IF NOT EXISTS team_statistics (
  team_stat_id TEXT PRIMARY KEY,
  team_id TEXT NOT NULL REFERENCES teams(team_id),
  match_id TEXT NOT NULL REFERENCES matches(match_id),
  source_id TEXT NOT NULL REFERENCES source_registry(source_id),
  snapshot_id TEXT NOT NULL REFERENCES source_snapshots(snapshot_id),
  shots REAL,
  shots_on_target REAL,
  corners REAL,
  fouls REAL,
  yellow_cards REAL,
  red_cards REAL,
  possession REAL,
  passes REAL,
  event_at_utc TEXT,
  captured_at_utc TEXT NOT NULL,
  data_status TEXT NOT NULL CHECK(data_status IN ('VERIFIED','UNVERIFIED','MISSING','UNKNOWN','CONFLICT')),
  validation_status TEXT NOT NULL CHECK(validation_status IN ('VERIFIED','UNVERIFIED','MISSING','UNKNOWN','CONFLICT','REJECTED')),
  license_status TEXT NOT NULL,
  UNIQUE(team_id, match_id, source_id, snapshot_id)
);
CREATE INDEX IF NOT EXISTS idx_team_statistics_history ON team_statistics(team_id, event_at_utc);

CREATE TRIGGER IF NOT EXISTS validate_team_statistics_timestamps
BEFORE INSERT ON team_statistics
WHEN julianday(NEW.captured_at_utc) IS NULL
  OR (NEW.event_at_utc IS NOT NULL AND julianday(NEW.event_at_utc) IS NULL)
  OR (NEW.captured_at_utc NOT LIKE '%Z' AND NEW.captured_at_utc NOT LIKE '%+__:__' AND NEW.captured_at_utc NOT LIKE '%-__:__')
BEGIN SELECT RAISE(ABORT, 'team statistics timestamps must be valid and timezone-aware'); END;

CREATE TABLE IF NOT EXISTS match_results (
  match_id TEXT NOT NULL REFERENCES matches(match_id),
  source_id TEXT NOT NULL REFERENCES source_registry(source_id),
  snapshot_id TEXT NOT NULL REFERENCES source_snapshots(snapshot_id),
  home_goals INTEGER,
  away_goals INTEGER,
  half_home_goals INTEGER,
  half_away_goals INTEGER,
  verification_status TEXT NOT NULL CHECK(verification_status IN ('VERIFIED','CONFLICT','UNVERIFIED','UNKNOWN')),
  PRIMARY KEY(match_id, source_id, snapshot_id),
  CHECK(home_goals IS NULL OR home_goals >= 0),
  CHECK(away_goals IS NULL OR away_goals >= 0)
);
CREATE TABLE IF NOT EXISTS xg_observations (
  xg_id TEXT PRIMARY KEY,
  match_id TEXT NOT NULL REFERENCES matches(match_id),
  source_id TEXT NOT NULL REFERENCES source_registry(source_id),
  snapshot_id TEXT NOT NULL REFERENCES source_snapshots(snapshot_id),
  home_xg REAL, away_xg REAL, home_xga REAL, away_xga REAL,
  shot_level_xg REAL, penalty_xg REAL, non_penalty_xg REAL,
  open_play_xg REAL, set_piece_xg REAL,
  captured_at_utc TEXT NOT NULL,
  data_status TEXT NOT NULL,
  CHECK(home_xg IS NULL OR home_xg >= 0),
  CHECK(away_xg IS NULL OR away_xg >= 0)
);
CREATE TABLE IF NOT EXISTS odds_snapshots (
  odds_id TEXT PRIMARY KEY,
  match_id TEXT NOT NULL REFERENCES matches(match_id),
  source_id TEXT NOT NULL REFERENCES source_registry(source_id),
  snapshot_id TEXT NOT NULL REFERENCES source_snapshots(snapshot_id),
  bookmaker_id TEXT,
  market TEXT NOT NULL,
  selection TEXT NOT NULL,
  decimal_odds REAL,
  captured_at_utc TEXT NOT NULL,
  data_status TEXT NOT NULL,
  CHECK(decimal_odds IS NULL OR decimal_odds > 1)
);
CREATE TABLE IF NOT EXISTS lineups (
  lineup_id TEXT PRIMARY KEY,
  match_id TEXT NOT NULL REFERENCES matches(match_id),
  team_id TEXT NOT NULL REFERENCES teams(team_id),
  source_id TEXT NOT NULL REFERENCES source_registry(source_id),
  snapshot_id TEXT NOT NULL REFERENCES source_snapshots(snapshot_id),
  lineup_status TEXT NOT NULL CHECK(lineup_status IN ('PROBABLE_LINEUP','CONFIRMED_LINEUP','UNKNOWN')),
  published_at_utc TEXT,
  captured_at_utc TEXT NOT NULL,
  payload_json TEXT NOT NULL,
  UNIQUE(match_id, team_id, source_id, snapshot_id)
);
CREATE TABLE IF NOT EXISTS player_availability (
  availability_id TEXT PRIMARY KEY,
  match_id TEXT NOT NULL REFERENCES matches(match_id),
  team_id TEXT NOT NULL REFERENCES teams(team_id),
  player_name TEXT NOT NULL,
  status TEXT NOT NULL CHECK(status IN ('INJURED','SUSPENDED','DOUBTFUL','AVAILABLE','RUMOUR','UNKNOWN')),
  source_id TEXT REFERENCES source_registry(source_id),
  snapshot_id TEXT REFERENCES source_snapshots(snapshot_id),
  evidence_ref TEXT,
  published_at_utc TEXT,
  captured_at_utc TEXT,
  verification_status TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS model_versions (
  model_version_id TEXT PRIMARY KEY,
  model_family TEXT NOT NULL CHECK(model_family IN ('FORM','XG','HARMAN','CORNER','CARD','SHOT','SCORELINE')),
  version_label TEXT NOT NULL,
  parameter_json TEXT NOT NULL,
  artifact_sha256 TEXT NOT NULL CHECK(length(artifact_sha256)=64),
  promotion_status TEXT NOT NULL CHECK(promotion_status IN ('BASELINE','CHALLENGER','PROMOTED','REJECTED','HOLD')),
  created_at_utc TEXT NOT NULL,
  UNIQUE(model_family, version_label)
);
CREATE TABLE IF NOT EXISTS predictions (
  prediction_id TEXT PRIMARY KEY,
  match_id TEXT NOT NULL REFERENCES matches(match_id),
  model_version_id TEXT NOT NULL REFERENCES model_versions(model_version_id),
  prediction_version INTEGER NOT NULL,
  created_at_utc TEXT NOT NULL,
  snapshot_max_captured_at_utc TEXT NOT NULL,
  source_manifest_sha256 TEXT NOT NULL CHECK(length(source_manifest_sha256)=64),
  feature_json TEXT NOT NULL,
  missing_fields_json TEXT NOT NULL,
  score_probabilities_json TEXT NOT NULL,
  predicted_home_goals INTEGER NOT NULL,
  predicted_away_goals INTEGER NOT NULL,
  UNIQUE(match_id, model_version_id, prediction_version)
);
CREATE TABLE IF NOT EXISTS prediction_locks (
  lock_id TEXT PRIMARY KEY,
  prediction_id TEXT NOT NULL UNIQUE REFERENCES predictions(prediction_id),
  locked_at_utc TEXT NOT NULL,
  lock_sha256 TEXT NOT NULL UNIQUE CHECK(length(lock_sha256)=64)
);
CREATE TABLE IF NOT EXISTS prediction_audits (
  audit_id TEXT PRIMARY KEY,
  prediction_id TEXT NOT NULL REFERENCES predictions(prediction_id),
  audited_at_utc TEXT NOT NULL,
  actual_home_goals INTEGER,
  actual_away_goals INTEGER,
  audit_payload_json TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS model_evaluations (
  evaluation_id TEXT PRIMARY KEY,
  model_version_id TEXT NOT NULL REFERENCES model_versions(model_version_id),
  league_id TEXT REFERENCES leagues(league_id),
  season_id TEXT REFERENCES seasons(season_id),
  window_start_utc TEXT NOT NULL,
  window_end_utc TEXT NOT NULL,
  sample_count INTEGER NOT NULL,
  metrics_json TEXT NOT NULL,
  evaluation_type TEXT NOT NULL CHECK(evaluation_type IN ('REAL_WALK_FORWARD','SYNTHETIC_UNIT','RETROSPECTIVE_RESEARCH'))
);

-- Enforce temporal integrity at the database boundary, not only in application code.
CREATE TRIGGER IF NOT EXISTS validate_prediction_pre_kickoff
BEFORE INSERT ON predictions
WHEN julianday(NEW.created_at_utc) IS NULL
  OR julianday(NEW.snapshot_max_captured_at_utc) IS NULL
  OR julianday(NEW.created_at_utc) >= julianday((SELECT kickoff_utc FROM matches WHERE match_id=NEW.match_id))
  OR julianday(NEW.snapshot_max_captured_at_utc) > julianday(NEW.created_at_utc)
BEGIN SELECT RAISE(ABORT, 'prediction and source snapshot must precede kickoff; snapshot must precede prediction'); END;

CREATE TRIGGER IF NOT EXISTS validate_lock_pre_kickoff
BEFORE INSERT ON prediction_locks
WHEN julianday(NEW.locked_at_utc) IS NULL
  OR julianday(NEW.locked_at_utc) >= julianday((SELECT m.kickoff_utc FROM matches m JOIN predictions p ON p.match_id=m.match_id WHERE p.prediction_id=NEW.prediction_id))
  OR julianday(NEW.locked_at_utc) < julianday((SELECT created_at_utc FROM predictions WHERE prediction_id=NEW.prediction_id))
BEGIN SELECT RAISE(ABORT, 'prediction lock must be created after prediction and before kickoff'); END;

-- Locks and audits are append-only. The application may append new prediction versions,
-- but may never update/delete a locked prediction or its audit row.
CREATE TRIGGER IF NOT EXISTS prevent_locked_prediction_update
BEFORE UPDATE ON predictions
WHEN EXISTS(SELECT 1 FROM prediction_locks WHERE prediction_id=OLD.prediction_id)
BEGIN SELECT RAISE(ABORT, 'locked prediction is immutable'); END;
CREATE TRIGGER IF NOT EXISTS prevent_locked_prediction_delete
BEFORE DELETE ON predictions
WHEN EXISTS(SELECT 1 FROM prediction_locks WHERE prediction_id=OLD.prediction_id)
BEGIN SELECT RAISE(ABORT, 'locked prediction cannot be deleted'); END;
CREATE TRIGGER IF NOT EXISTS prevent_lock_update
BEFORE UPDATE ON prediction_locks
BEGIN SELECT RAISE(ABORT, 'prediction locks are append-only'); END;
CREATE TRIGGER IF NOT EXISTS prevent_lock_delete
BEFORE DELETE ON prediction_locks
BEGIN SELECT RAISE(ABORT, 'prediction locks are append-only'); END;
CREATE TRIGGER IF NOT EXISTS prevent_audit_update
BEFORE UPDATE ON prediction_audits
BEGIN SELECT RAISE(ABORT, 'prediction audits are append-only'); END;
CREATE TRIGGER IF NOT EXISTS prevent_audit_delete
BEFORE DELETE ON prediction_audits
BEGIN SELECT RAISE(ABORT, 'prediction audits are append-only'); END;
