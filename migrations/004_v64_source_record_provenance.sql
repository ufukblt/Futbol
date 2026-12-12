-- V64 Phase 1: source-record provenance and license/validation fields for all evidence tables.
ALTER TABLE team_statistics ADD COLUMN source_record_id TEXT;
ALTER TABLE team_statistics ADD COLUMN source_url TEXT;
ALTER TABLE player_statistics ADD COLUMN source_record_id TEXT;
ALTER TABLE player_statistics ADD COLUMN source_url TEXT;
ALTER TABLE referee_assignments ADD COLUMN source_record_id TEXT;
ALTER TABLE referee_assignments ADD COLUMN source_url TEXT;
ALTER TABLE match_results ADD COLUMN source_record_id TEXT;
ALTER TABLE match_results ADD COLUMN source_url TEXT;
ALTER TABLE match_results ADD COLUMN event_at_utc TEXT;
ALTER TABLE match_results ADD COLUMN captured_at_utc TEXT;
ALTER TABLE match_results ADD COLUMN license_status TEXT;
ALTER TABLE match_results ADD COLUMN validation_status TEXT;
ALTER TABLE xg_observations ADD COLUMN source_record_id TEXT;
ALTER TABLE xg_observations ADD COLUMN source_url TEXT;
ALTER TABLE xg_observations ADD COLUMN event_at_utc TEXT;
ALTER TABLE xg_observations ADD COLUMN license_status TEXT;
ALTER TABLE xg_observations ADD COLUMN validation_status TEXT;
ALTER TABLE odds_snapshots ADD COLUMN source_record_id TEXT;
ALTER TABLE odds_snapshots ADD COLUMN source_url TEXT;
ALTER TABLE odds_snapshots ADD COLUMN event_at_utc TEXT;
ALTER TABLE odds_snapshots ADD COLUMN license_status TEXT;
ALTER TABLE odds_snapshots ADD COLUMN validation_status TEXT;
ALTER TABLE lineups ADD COLUMN source_record_id TEXT;
ALTER TABLE lineups ADD COLUMN source_url TEXT;
ALTER TABLE lineups ADD COLUMN license_status TEXT;
ALTER TABLE lineups ADD COLUMN validation_status TEXT;
ALTER TABLE player_availability ADD COLUMN source_record_id TEXT;
ALTER TABLE player_availability ADD COLUMN source_url TEXT;
ALTER TABLE player_availability ADD COLUMN license_status TEXT;
ALTER TABLE player_availability ADD COLUMN validation_status TEXT;

CREATE TRIGGER IF NOT EXISTS validate_match_result_evidence_timestamps
BEFORE INSERT ON match_results
WHEN (NEW.captured_at_utc IS NOT NULL AND
      ((substr(NEW.captured_at_utc,-1) <> 'Z' AND substr(NEW.captured_at_utc,-6) <> '+00:00') OR julianday(NEW.captured_at_utc) IS NULL))
  OR (NEW.event_at_utc IS NOT NULL AND
      ((substr(NEW.event_at_utc,-1) <> 'Z' AND substr(NEW.event_at_utc,-6) <> '+00:00') OR julianday(NEW.event_at_utc) IS NULL))
BEGIN SELECT RAISE(ABORT, 'match result evidence timestamps must be UTC'); END;

CREATE TRIGGER IF NOT EXISTS validate_xg_evidence_timestamps
BEFORE INSERT ON xg_observations
WHEN (substr(NEW.captured_at_utc,-1) <> 'Z' AND substr(NEW.captured_at_utc,-6) <> '+00:00')
  OR julianday(NEW.captured_at_utc) IS NULL
  OR (NEW.event_at_utc IS NOT NULL AND
      ((substr(NEW.event_at_utc,-1) <> 'Z' AND substr(NEW.event_at_utc,-6) <> '+00:00') OR julianday(NEW.event_at_utc) IS NULL))
BEGIN SELECT RAISE(ABORT, 'xG evidence timestamps must be UTC'); END;

CREATE TRIGGER IF NOT EXISTS validate_odds_evidence_timestamps
BEFORE INSERT ON odds_snapshots
WHEN (substr(NEW.captured_at_utc,-1) <> 'Z' AND substr(NEW.captured_at_utc,-6) <> '+00:00')
  OR julianday(NEW.captured_at_utc) IS NULL
  OR (NEW.event_at_utc IS NOT NULL AND
      ((substr(NEW.event_at_utc,-1) <> 'Z' AND substr(NEW.event_at_utc,-6) <> '+00:00') OR julianday(NEW.event_at_utc) IS NULL))
BEGIN SELECT RAISE(ABORT, 'odds evidence timestamps must be UTC'); END;
