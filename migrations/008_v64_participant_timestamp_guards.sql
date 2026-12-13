-- V64 additive UTC guards for remaining participant evidence tables.
-- Existing migration files are immutable once checksummed; this is migration 008.

CREATE TRIGGER IF NOT EXISTS validate_player_statistics_timestamps_utc
BEFORE INSERT ON player_statistics
WHEN (substr(NEW.captured_at_utc,-1) <> 'Z' AND substr(NEW.captured_at_utc,-6) <> '+00:00')
  OR julianday(NEW.captured_at_utc) IS NULL
  OR (NEW.event_at_utc IS NOT NULL AND
      ((substr(NEW.event_at_utc,-1) <> 'Z' AND substr(NEW.event_at_utc,-6) <> '+00:00')
       OR julianday(NEW.event_at_utc) IS NULL))
BEGIN SELECT RAISE(ABORT, 'player statistics timestamps must be UTC'); END;

CREATE TRIGGER IF NOT EXISTS validate_referee_assignment_timestamps_utc
BEFORE INSERT ON referee_assignments
WHEN (substr(NEW.captured_at_utc,-1) <> 'Z' AND substr(NEW.captured_at_utc,-6) <> '+00:00')
  OR julianday(NEW.captured_at_utc) IS NULL
  OR (NEW.published_at_utc IS NOT NULL AND
      ((substr(NEW.published_at_utc,-1) <> 'Z' AND substr(NEW.published_at_utc,-6) <> '+00:00')
       OR julianday(NEW.published_at_utc) IS NULL))
BEGIN SELECT RAISE(ABORT, 'referee assignment timestamps must be UTC'); END;

CREATE TRIGGER IF NOT EXISTS validate_lineup_timestamps_utc
BEFORE INSERT ON lineups
WHEN (substr(NEW.captured_at_utc,-1) <> 'Z' AND substr(NEW.captured_at_utc,-6) <> '+00:00')
  OR julianday(NEW.captured_at_utc) IS NULL
  OR (NEW.published_at_utc IS NOT NULL AND
      ((substr(NEW.published_at_utc,-1) <> 'Z' AND substr(NEW.published_at_utc,-6) <> '+00:00')
       OR julianday(NEW.published_at_utc) IS NULL))
BEGIN SELECT RAISE(ABORT, 'lineup timestamps must be UTC'); END;

CREATE TRIGGER IF NOT EXISTS validate_player_availability_timestamps_utc
BEFORE INSERT ON player_availability
WHEN (NEW.captured_at_utc IS NOT NULL AND
      ((substr(NEW.captured_at_utc,-1) <> 'Z' AND substr(NEW.captured_at_utc,-6) <> '+00:00')
       OR julianday(NEW.captured_at_utc) IS NULL))
  OR (NEW.published_at_utc IS NOT NULL AND
      ((substr(NEW.published_at_utc,-1) <> 'Z' AND substr(NEW.published_at_utc,-6) <> '+00:00')
       OR julianday(NEW.published_at_utc) IS NULL))
BEGIN SELECT RAISE(ABORT, 'player availability timestamps must be UTC'); END;
