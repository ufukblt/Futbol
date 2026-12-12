-- V64 separates provider-native record identifiers from internal stable row IDs.
-- A derived hash is not a provider record ID and must never be represented as one.
ALTER TABLE match_observations ADD COLUMN internal_row_id TEXT;
CREATE UNIQUE INDEX IF NOT EXISTS idx_match_observations_internal_row_id
  ON match_observations(internal_row_id) WHERE internal_row_id IS NOT NULL;

ALTER TABLE match_results ADD COLUMN internal_row_id TEXT;
CREATE UNIQUE INDEX IF NOT EXISTS idx_match_results_internal_row_id
  ON match_results(internal_row_id) WHERE internal_row_id IS NOT NULL;

ALTER TABLE team_statistics ADD COLUMN internal_row_id TEXT;
CREATE UNIQUE INDEX IF NOT EXISTS idx_team_statistics_internal_row_id
  ON team_statistics(internal_row_id) WHERE internal_row_id IS NOT NULL;

ALTER TABLE player_statistics ADD COLUMN internal_row_id TEXT;
CREATE UNIQUE INDEX IF NOT EXISTS idx_player_statistics_internal_row_id
  ON player_statistics(internal_row_id) WHERE internal_row_id IS NOT NULL;

ALTER TABLE referee_assignments ADD COLUMN internal_row_id TEXT;
CREATE UNIQUE INDEX IF NOT EXISTS idx_referee_assignments_internal_row_id
  ON referee_assignments(internal_row_id) WHERE internal_row_id IS NOT NULL;

ALTER TABLE xg_observations ADD COLUMN internal_row_id TEXT;
CREATE UNIQUE INDEX IF NOT EXISTS idx_xg_observations_internal_row_id
  ON xg_observations(internal_row_id) WHERE internal_row_id IS NOT NULL;

ALTER TABLE odds_snapshots ADD COLUMN internal_row_id TEXT;
CREATE UNIQUE INDEX IF NOT EXISTS idx_odds_snapshots_internal_row_id
  ON odds_snapshots(internal_row_id) WHERE internal_row_id IS NOT NULL;

ALTER TABLE lineups ADD COLUMN internal_row_id TEXT;
CREATE UNIQUE INDEX IF NOT EXISTS idx_lineups_internal_row_id
  ON lineups(internal_row_id) WHERE internal_row_id IS NOT NULL;

ALTER TABLE player_availability ADD COLUMN internal_row_id TEXT;
CREATE UNIQUE INDEX IF NOT EXISTS idx_player_availability_internal_row_id
  ON player_availability(internal_row_id) WHERE internal_row_id IS NOT NULL;
