-- V64 additive UTC validation triggers. team_statistics is created by
-- 002_v64_team_player_referee_stats.sql; this migration only adds temporal guards.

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
