import sqlite3
import unittest
from pathlib import Path

MIGRATIONS = Path(__file__).parent / "migrations"


class V64DatabaseSchemaTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        for migration in sorted(MIGRATIONS.glob("*.sql")):
            self.db.executescript(migration.read_text(encoding="utf-8"))
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.executescript("""
          INSERT INTO leagues VALUES ('PL','Premier League','GB','2026-12-13T00:00:00Z');
          INSERT INTO seasons VALUES ('PL-2627','PL','2026/27');
          INSERT INTO teams VALUES ('A','PL','Arsenal');
          INSERT INTO teams VALUES ('B','PL','Chelsea');
          INSERT INTO teams VALUES ('C','PL','Manchester City');
          INSERT INTO leagues VALUES ('ES','La Liga','ES','2026-12-13T00:00:00Z');
          INSERT INTO seasons VALUES ('ES-2627','ES','2026/27');
          INSERT INTO teams VALUES ('X','ES','Barcelona');
          INSERT INTO source_registry VALUES ('SRC2','Other source','UNKNOWN','test only',NULL,'2026-12-13T00:00:00Z');
          INSERT INTO source_snapshots VALUES ('SNAP2','SRC2','2026-12-13T00:00:00Z',NULL,
             'eeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee',NULL,'UNKNOWN');
          INSERT INTO source_registry VALUES ('SRC','Test source','UNKNOWN','test only',NULL,'2026-12-13T00:00:00Z');
          INSERT INTO source_snapshots VALUES ('SNAP','SRC','2026-12-13T00:00:00Z',NULL,
             'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa',NULL,'UNKNOWN');
          INSERT INTO matches VALUES ('M1','PL','PL-2627','2026-12-20T15:00:00Z','A','B','SCHEDULED','2026-12-13T00:00:00Z');
          INSERT INTO model_versions VALUES ('MV','FORM','v1','{}',
             'bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb','BASELINE','2026-12-13T00:00:00Z');
          INSERT INTO predictions VALUES ('P1','M1','MV',1,'2026-12-13T10:00:00Z','2026-12-13T00:00:00Z',
             'cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc','{}','[]','{}',1,0);
          INSERT INTO prediction_locks VALUES ('L1','P1','2026-12-13T10:01:00Z',
             'dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd');
        """)

    def tearDown(self):
        self.db.close()

    def test_locked_prediction_cannot_be_updated_or_deleted(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("UPDATE predictions SET predicted_home_goals=9 WHERE prediction_id='P1'")
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("DELETE FROM predictions WHERE prediction_id='P1'")

    def test_lock_is_append_only(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("UPDATE prediction_locks SET lock_sha256=? WHERE lock_id='L1'", ("e"*64,))
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("DELETE FROM prediction_locks WHERE lock_id='L1'")

    def test_team_statistics_table_preserves_source_and_nulls(self):
        self.db.execute("""INSERT INTO team_statistics
          (team_stat_id,match_id,team_id,source_id,snapshot_id,shots,captured_at_utc,
           event_at_utc,data_status,validation_status,license_status)
          VALUES ('TS1','M1','A','SRC','SNAP',NULL,'2026-12-13T00:00:00Z',
                  '2026-12-12T15:00:00Z','MISSING','UNKNOWN','UNKNOWN')""")
        row=self.db.execute("SELECT shots,license_status,validation_status FROM team_statistics WHERE team_stat_id='TS1'").fetchone()
        self.assertEqual(row,(None,'UNKNOWN','UNKNOWN'))

    def test_team_statistics_rejects_unknown_team(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("""INSERT INTO team_statistics
              (team_stat_id,team_id,match_id,source_id,snapshot_id,captured_at_utc,
               data_status,validation_status,license_status)
              VALUES ('TS2','NO_TEAM','M1','SRC','SNAP','2026-12-13T00:00:00Z',
                      'UNKNOWN','UNKNOWN','UNKNOWN')""")

    def test_team_statistics_rejects_naive_capture_timestamp(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("""INSERT INTO team_statistics
              (team_stat_id,team_id,match_id,source_id,snapshot_id,captured_at_utc,
               data_status,validation_status,license_status)
              VALUES ('TS3','A','M1','SRC','SNAP','2026-12-13T00:00:00',
                      'UNKNOWN','UNKNOWN','UNKNOWN')""")

    def test_evidence_tables_have_source_record_and_license_metadata(self):
        expected = {
            "match_results": {"source_record_id", "source_record_ids_json", "internal_row_id", "event_at_utc", "captured_at_utc", "license_status", "validation_status"},
            "team_statistics": {"source_record_id", "source_record_ids_json", "internal_row_id", "source_url", "event_at_utc", "captured_at_utc", "license_status", "validation_status"},
            "xg_observations": {"source_record_id", "internal_row_id", "source_url", "event_at_utc", "captured_at_utc", "license_status", "validation_status"},
            "odds_snapshots": {"source_record_id", "internal_row_id", "source_url", "event_at_utc", "captured_at_utc", "license_status", "validation_status"},
            "lineups": {"source_record_id", "internal_row_id", "source_url", "captured_at_utc", "license_status", "validation_status"},
            "player_availability": {"source_record_id", "internal_row_id", "source_url", "captured_at_utc", "license_status", "validation_status"},
        }
        for table, required in expected.items():
            columns = {row[1] for row in self.db.execute(f"PRAGMA table_info({table})")}
            self.assertTrue(required.issubset(columns), f"{table} missing {required - columns}")

    def test_match_rejects_season_from_another_league(self):
        with self.assertRaisesRegex(sqlite3.IntegrityError, "same competition"):
            self.db.execute("""INSERT INTO matches VALUES
              ('M_BAD_SEASON','PL','ES-2627','2026-12-21T15:00:00Z','A','B','SCHEDULED','2026-12-13T00:00:00Z')""")

    def test_match_rejects_team_from_another_league(self):
        with self.assertRaisesRegex(sqlite3.IntegrityError, "same competition"):
            self.db.execute("""INSERT INTO matches VALUES
              ('M_BAD_TEAM','PL','PL-2627','2026-12-21T15:00:00Z','A','X','SCHEDULED','2026-12-13T00:00:00Z')""")

    def test_team_statistics_rejects_non_participant_team(self):
        with self.assertRaisesRegex(sqlite3.IntegrityError, "participate"):
            self.db.execute("""INSERT INTO team_statistics
              (team_stat_id,match_id,team_id,source_id,snapshot_id,captured_at_utc,
               data_status,validation_status,license_status)
              VALUES ('TS_BAD','M1','C','SRC','SNAP','2026-12-13T00:00:00Z',
                      'UNKNOWN','UNKNOWN','UNKNOWN')""")

    def test_lineup_rejects_non_participant_team(self):
        with self.assertRaisesRegex(sqlite3.IntegrityError, "participate"):
            self.db.execute("""INSERT INTO lineups
              (lineup_id,match_id,team_id,source_id,snapshot_id,lineup_status,
               captured_at_utc,payload_json)
              VALUES ('LU_BAD','M1','C','SRC','SNAP','UNKNOWN','2026-12-13T00:00:00Z','{}')""")

    def test_observation_rejects_mismatched_source_snapshot(self):
        with self.assertRaisesRegex(sqlite3.IntegrityError, "source_id must match"):
            self.db.execute("""INSERT INTO match_observations
              (observation_id,match_id,source_id,snapshot_id,field_name,captured_at_utc,
               data_status,validation_status,license_status)
              VALUES ('OBS_BAD','M1','SRC','SNAP2','home_goals','2026-12-13T00:00:00Z',
                      'UNKNOWN','UNKNOWN','UNKNOWN')""")

    def test_missing_xg_stays_null(self):
        self.db.execute("""INSERT INTO xg_observations
          (xg_id,match_id,source_id,snapshot_id,captured_at_utc,data_status)
          VALUES ('X1','M1','SRC','SNAP','2026-12-13T00:00:00Z','UNKNOWN')""")
        row=self.db.execute("SELECT home_xg,away_xg FROM xg_observations WHERE xg_id='X1'").fetchone()
        self.assertEqual(row,(None,None))

    def _insert_prediction(self, prediction_id, created_at, snapshot_at):
        self.db.execute("""INSERT INTO predictions VALUES
          (?, 'M1','MV',2,?,?,?,
           '{}','[]','{}',1,0)""",
          (prediction_id, created_at, snapshot_at, 'c'*64))

    def test_prediction_must_precede_kickoff(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self._insert_prediction('P_LATE','2026-12-20T16:00:00Z','2026-12-20T14:00:00Z')

    def test_source_snapshot_must_precede_prediction(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self._insert_prediction('P_LEAK','2026-12-13T10:00:00Z','2026-12-13T10:00:01Z')

    def test_lock_must_precede_kickoff(self):
        self._insert_prediction('P2','2026-12-13T10:00:00Z','2026-12-13T09:00:00Z')
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("""INSERT INTO prediction_locks VALUES
              ('L2','P2','2026-12-20T16:00:00Z',?)""", ('e'*64,))

    def test_foreign_keys_are_enforced(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("""INSERT INTO odds_snapshots
              (odds_id,match_id,source_id,snapshot_id,market,selection,captured_at_utc,data_status)
              VALUES ('O1','NO_MATCH','SRC','SNAP','1X2','HOME','2026-12-13T00:00:00Z','UNKNOWN')""")


    def test_player_statistics_rejects_naive_event_timestamp(self):
        with self.assertRaisesRegex(sqlite3.IntegrityError, "player statistics timestamps must be UTC"):
            self.db.execute("""INSERT INTO player_statistics
              (player_stat_id,match_id,team_id,player_name,source_id,snapshot_id,
               captured_at_utc,event_at_utc,data_status,validation_status,license_status)
              VALUES ('PS_BAD','M1','A','Player A','SRC','SNAP',
               '2026-12-13T00:00:00Z','2026-12-13T15:00:00',
               'UNKNOWN','UNKNOWN','UNKNOWN')""")

    def test_referee_assignment_rejects_naive_published_timestamp(self):
        with self.assertRaisesRegex(sqlite3.IntegrityError, "referee assignment timestamps must be UTC"):
            self.db.execute("""INSERT INTO referee_assignments
              (referee_assignment_id,match_id,referee_name,source_id,snapshot_id,
               published_at_utc,captured_at_utc,data_status,validation_status,license_status)
              VALUES ('REF_BAD','M1','Referee A','SRC','SNAP',
               '2026-12-13T00:00:00','2026-12-13T00:01:00Z',
               'UNKNOWN','UNKNOWN','UNKNOWN')""")

    def test_lineup_rejects_naive_published_timestamp(self):
        with self.assertRaisesRegex(sqlite3.IntegrityError, "lineup timestamps must be UTC"):
            self.db.execute("""INSERT INTO lineups
              (lineup_id,match_id,team_id,source_id,snapshot_id,lineup_status,
               published_at_utc,captured_at_utc,payload_json)
              VALUES ('LU_BAD_TIME','M1','A','SRC','SNAP','UNKNOWN',
               '2026-12-13T00:00:00','2026-12-13T00:01:00Z','{}')""")

    def test_player_availability_rejects_naive_capture_timestamp(self):
        with self.assertRaisesRegex(sqlite3.IntegrityError, "player availability timestamps must be UTC"):
            self.db.execute("""INSERT INTO player_availability
              (availability_id,match_id,team_id,player_name,status,source_id,snapshot_id,
               published_at_utc,captured_at_utc,verification_status)
              VALUES ('AV_BAD','M1','A','Player A','UNKNOWN','SRC','SNAP',
               '2026-12-13T00:00:00Z','2026-12-13T00:01:00','UNKNOWN')""")

if __name__ == "__main__":
    unittest.main()
