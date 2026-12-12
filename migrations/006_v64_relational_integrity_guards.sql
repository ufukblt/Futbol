-- V64 additive relational-integrity guards.
-- Foreign keys prove referenced rows exist; these triggers also prove the
-- referenced teams and season belong to the match's canonical competition.

CREATE TRIGGER IF NOT EXISTS validate_match_competition_identity
BEFORE INSERT ON matches
WHEN (SELECT league_id FROM seasons WHERE season_id=NEW.season_id) <> NEW.league_id
  OR (SELECT league_id FROM teams WHERE team_id=NEW.home_team_id) <> NEW.league_id
  OR (SELECT league_id FROM teams WHERE team_id=NEW.away_team_id) <> NEW.league_id
BEGIN SELECT RAISE(ABORT, 'match league, season and both teams must belong to the same competition'); END;

CREATE TRIGGER IF NOT EXISTS validate_match_competition_identity_update
BEFORE UPDATE OF league_id, season_id, home_team_id, away_team_id ON matches
WHEN (SELECT league_id FROM seasons WHERE season_id=NEW.season_id) <> NEW.league_id
  OR (SELECT league_id FROM teams WHERE team_id=NEW.home_team_id) <> NEW.league_id
  OR (SELECT league_id FROM teams WHERE team_id=NEW.away_team_id) <> NEW.league_id
BEGIN SELECT RAISE(ABORT, 'match league, season and both teams must belong to the same competition'); END;

CREATE TRIGGER IF NOT EXISTS validate_team_statistics_fixture_membership
BEFORE INSERT ON team_statistics
WHEN NOT EXISTS (
  SELECT 1 FROM matches m WHERE m.match_id=NEW.match_id
    AND NEW.team_id IN (m.home_team_id, m.away_team_id)
)
BEGIN SELECT RAISE(ABORT, 'team statistics team must participate in the referenced match'); END;

CREATE TRIGGER IF NOT EXISTS validate_team_statistics_fixture_membership_update
BEFORE UPDATE OF match_id, team_id ON team_statistics
WHEN NOT EXISTS (
  SELECT 1 FROM matches m WHERE m.match_id=NEW.match_id
    AND NEW.team_id IN (m.home_team_id, m.away_team_id)
)
BEGIN SELECT RAISE(ABORT, 'team statistics team must participate in the referenced match'); END;

CREATE TRIGGER IF NOT EXISTS validate_player_statistics_fixture_membership
BEFORE INSERT ON player_statistics
WHEN NOT EXISTS (
  SELECT 1 FROM matches m WHERE m.match_id=NEW.match_id
    AND NEW.team_id IN (m.home_team_id, m.away_team_id)
)
BEGIN SELECT RAISE(ABORT, 'player statistics team must participate in the referenced match'); END;

CREATE TRIGGER IF NOT EXISTS validate_lineup_fixture_membership
BEFORE INSERT ON lineups
WHEN NOT EXISTS (
  SELECT 1 FROM matches m WHERE m.match_id=NEW.match_id
    AND NEW.team_id IN (m.home_team_id, m.away_team_id)
)
BEGIN SELECT RAISE(ABORT, 'lineup team must participate in the referenced match'); END;

CREATE TRIGGER IF NOT EXISTS validate_availability_fixture_membership
BEFORE INSERT ON player_availability
WHEN NOT EXISTS (
  SELECT 1 FROM matches m WHERE m.match_id=NEW.match_id
    AND NEW.team_id IN (m.home_team_id, m.away_team_id)
)
BEGIN SELECT RAISE(ABORT, 'availability team must participate in the referenced match'); END;

CREATE TRIGGER IF NOT EXISTS validate_observation_snapshot_source
BEFORE INSERT ON match_observations
WHEN (SELECT source_id FROM source_snapshots WHERE snapshot_id=NEW.snapshot_id) <> NEW.source_id
BEGIN SELECT RAISE(ABORT, 'observation source_id must match source snapshot source_id'); END;

CREATE TRIGGER IF NOT EXISTS validate_result_snapshot_source
BEFORE INSERT ON match_results
WHEN (SELECT source_id FROM source_snapshots WHERE snapshot_id=NEW.snapshot_id) <> NEW.source_id
BEGIN SELECT RAISE(ABORT, 'result source_id must match source snapshot source_id'); END;

CREATE TRIGGER IF NOT EXISTS validate_team_stats_snapshot_source
BEFORE INSERT ON team_statistics
WHEN (SELECT source_id FROM source_snapshots WHERE snapshot_id=NEW.snapshot_id) <> NEW.source_id
BEGIN SELECT RAISE(ABORT, 'team statistics source_id must match source snapshot source_id'); END;

CREATE TRIGGER IF NOT EXISTS validate_player_stats_snapshot_source
BEFORE INSERT ON player_statistics
WHEN (SELECT source_id FROM source_snapshots WHERE snapshot_id=NEW.snapshot_id) <> NEW.source_id
BEGIN SELECT RAISE(ABORT, 'player statistics source_id must match source snapshot source_id'); END;

CREATE TRIGGER IF NOT EXISTS validate_referee_snapshot_source
BEFORE INSERT ON referee_assignments
WHEN (SELECT source_id FROM source_snapshots WHERE snapshot_id=NEW.snapshot_id) <> NEW.source_id
BEGIN SELECT RAISE(ABORT, 'referee source_id must match source snapshot source_id'); END;

CREATE TRIGGER IF NOT EXISTS validate_xg_snapshot_source
BEFORE INSERT ON xg_observations
WHEN (SELECT source_id FROM source_snapshots WHERE snapshot_id=NEW.snapshot_id) <> NEW.source_id
BEGIN SELECT RAISE(ABORT, 'xG source_id must match source snapshot source_id'); END;

CREATE TRIGGER IF NOT EXISTS validate_odds_snapshot_source
BEFORE INSERT ON odds_snapshots
WHEN (SELECT source_id FROM source_snapshots WHERE snapshot_id=NEW.snapshot_id) <> NEW.source_id
BEGIN SELECT RAISE(ABORT, 'odds source_id must match source snapshot source_id'); END;

CREATE TRIGGER IF NOT EXISTS validate_lineup_snapshot_source
BEFORE INSERT ON lineups
WHEN (SELECT source_id FROM source_snapshots WHERE snapshot_id=NEW.snapshot_id) <> NEW.source_id
BEGIN SELECT RAISE(ABORT, 'lineup source_id must match source snapshot source_id'); END;

CREATE TRIGGER IF NOT EXISTS validate_availability_snapshot_source
BEFORE INSERT ON player_availability
WHEN NEW.source_id IS NOT NULL AND NEW.snapshot_id IS NOT NULL
 AND (SELECT source_id FROM source_snapshots WHERE snapshot_id=NEW.snapshot_id) <> NEW.source_id
BEGIN SELECT RAISE(ABORT, 'availability source_id must match source snapshot source_id'); END;
