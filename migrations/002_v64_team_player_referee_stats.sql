-- V64 additional team/player/referee statistics.
CREATE TABLE IF NOT EXISTS team_statistics (
  team_stat_id TEXT PRIMARY KEY,
  match_id TEXT NOT NULL REFERENCES matches(match_id),
  team_id TEXT NOT NULL REFERENCES teams(team_id),
  source_id TEXT NOT NULL REFERENCES source_registry(source_id),
  snapshot_id TEXT NOT NULL REFERENCES source_snapshots(snapshot_id),
  shots INTEGER,
  shots_on_target INTEGER,
  shots_off_target INTEGER,
  big_chances INTEGER,
  possession_pct REAL,
  corners INTEGER,
  fouls INTEGER,
  yellow_cards INTEGER,
  red_cards INTEGER,
  captured_at_utc TEXT NOT NULL,
  event_at_utc TEXT,
  data_status TEXT NOT NULL,
  validation_status TEXT NOT NULL,
  license_status TEXT NOT NULL,
  UNIQUE(match_id, team_id, source_id, snapshot_id),
  CHECK(shots IS NULL OR shots >= 0),
  CHECK(shots_on_target IS NULL OR shots_on_target >= 0),
  CHECK(shots_off_target IS NULL OR shots_off_target >= 0),
  CHECK(possession_pct IS NULL OR (possession_pct >= 0 AND possession_pct <= 100)),
  CHECK(corners IS NULL OR corners >= 0)
);
CREATE INDEX IF NOT EXISTS idx_team_statistics_match ON team_statistics(match_id, team_id);

CREATE TABLE IF NOT EXISTS player_statistics (
  player_stat_id TEXT PRIMARY KEY,
  match_id TEXT NOT NULL REFERENCES matches(match_id),
  team_id TEXT NOT NULL REFERENCES teams(team_id),
  player_id TEXT,
  player_name TEXT NOT NULL,
  source_id TEXT NOT NULL REFERENCES source_registry(source_id),
  snapshot_id TEXT NOT NULL REFERENCES source_snapshots(snapshot_id),
  minutes_played REAL,
  shots INTEGER,
  shots_on_target INTEGER,
  goals INTEGER,
  assists INTEGER,
  player_xg REAL,
  player_xa REAL,
  captured_at_utc TEXT NOT NULL,
  event_at_utc TEXT,
  data_status TEXT NOT NULL,
  validation_status TEXT NOT NULL,
  license_status TEXT NOT NULL,
  CHECK(minutes_played IS NULL OR (minutes_played >= 0 AND minutes_played <= 130)),
  CHECK(player_xg IS NULL OR player_xg >= 0),
  CHECK(player_xa IS NULL OR player_xa >= 0)
);
CREATE INDEX IF NOT EXISTS idx_player_statistics_match ON player_statistics(match_id, team_id);

CREATE TABLE IF NOT EXISTS referee_assignments (
  referee_assignment_id TEXT PRIMARY KEY,
  match_id TEXT NOT NULL REFERENCES matches(match_id),
  referee_name TEXT NOT NULL,
  source_id TEXT NOT NULL REFERENCES source_registry(source_id),
  snapshot_id TEXT NOT NULL REFERENCES source_snapshots(snapshot_id),
  published_at_utc TEXT,
  captured_at_utc TEXT NOT NULL,
  data_status TEXT NOT NULL,
  validation_status TEXT NOT NULL,
  license_status TEXT NOT NULL,
  UNIQUE(match_id, source_id, snapshot_id)
);
