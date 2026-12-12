-- V64 Phase 1 additive migration: team-level match statistics and UTC guards.
-- Safe to apply after 001_v64_core_schema.sql; existing records are not rewritten.

CREATE TABLE IF NOT EXISTS team_statistics (
  statistic_id TEXT PRIMARY KEY,
  match_id TEXT NOT NULL REFERENCES matches(match_id),
  team_id TEXT NOT NULL REFERENCES teams(team_id),
  venue TEXT NOT NULL CHECK(venue IN ('HOME','AWAY')),
  statistic_name TEXT NOT NULL,
  numeric_value REAL,
  text_value TEXT,
  source_id TEXT NOT NULL REFERENCES source_registry(source_id),
  snapshot_id TEXT NOT NULL REFERENCES source_snapshots(snapshot_id),
  event_at_utc TEXT,
  captured_at_utc TEXT NOT NULL,
  data_status TEXT NOT NULL CHECK(data_status IN ('VERIFIED','UNVERIFIED','MISSING','UNKNOWN','NOT_AVAILABLE','CONFLICT')),
  validation_status TEXT NOT NULL,
  license_status TEXT NOT NULL,
  UNIQUE(match_id, team_id, statistic_name, source_id, snapshot_id),
  CHECK(numeric_value IS NULL OR numeric_value = numeric_value)
);
CREATE INDEX IF NOT EXISTS idx_team_statistics_match_team
  ON team_statistics(match_id, team_id, statistic_name);

CREATE TRIGGER IF NOT EXISTS validate_match_kickoff_utc
BEFORE INSERT ON matches
WHEN (substr(NEW.kickoff_utc, -1) <> 'Z' AND substr(NEW.kickoff_utc, -6) <> '+00:00')
  OR julianday(NEW.kickoff_utc) IS NULL
BEGIN SELECT RAISE(ABORT, 'match kickoff must be an ISO timestamp in UTC'); END;

CREATE TRIGGER IF NOT EXISTS validate_snapshot_capture_utc
BEFORE INSERT ON source_snapshots
WHEN (substr(NEW.captured_at_utc, -1) <> 'Z' AND substr(NEW.captured_at_utc, -6) <> '+00:00')
  OR julianday(NEW.captured_at_utc) IS NULL
BEGIN SELECT RAISE(ABORT, 'source snapshot capture timestamp must be UTC'); END;

CREATE TRIGGER IF NOT EXISTS validate_match_observation_timestamps_utc
BEFORE INSERT ON match_observations
WHEN (substr(NEW.captured_at_utc, -1) <> 'Z' AND substr(NEW.captured_at_utc, -6) <> '+00:00')
  OR julianday(NEW.captured_at_utc) IS NULL
  OR (NEW.event_at_utc IS NOT NULL AND
      ((substr(NEW.event_at_utc, -1) <> 'Z' AND substr(NEW.event_at_utc, -6) <> '+00:00')
       OR julianday(NEW.event_at_utc) IS NULL))
BEGIN SELECT RAISE(ABORT, 'observation timestamps must be UTC'); END;

CREATE TRIGGER IF NOT EXISTS validate_team_statistics_timestamps_utc
BEFORE INSERT ON team_statistics
WHEN (substr(NEW.captured_at_utc, -1) <> 'Z' AND substr(NEW.captured_at_utc, -6) <> '+00:00')
  OR julianday(NEW.captured_at_utc) IS NULL
  OR (NEW.event_at_utc IS NOT NULL AND
      ((substr(NEW.event_at_utc, -1) <> 'Z' AND substr(NEW.event_at_utc, -6) <> '+00:00')
       OR julianday(NEW.event_at_utc) IS NULL))
BEGIN SELECT RAISE(ABORT, 'team statistic timestamps must be UTC'); END;
