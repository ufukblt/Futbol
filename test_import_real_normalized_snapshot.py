import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from import_normalized_data_to_sqlite import import_normalized
from v64_database import initialize_database


class RealNormalizedSnapshotImportTests(unittest.TestCase):
    def test_full_1752_fixture_snapshot_imports_without_orphans(self):
        root = Path(__file__).parent
        fixtures = root / "normalized_data" / "normalized_fixtures.csv"
        observations = root / "normalized_data" / "normalized_observations.csv"
        if not fixtures.exists() or not observations.exists():
            self.skipTest("persisted normalized snapshot is not included in this checkout")
        with tempfile.TemporaryDirectory() as tmp:
            database = initialize_database(Path(tmp) / "snapshot.sqlite")
            result = import_normalized(
                fixtures, observations, database,
                season="2026/27", now="2026-12-13T23:59:00Z"
            )
            self.assertEqual(result["fixtures_seen"], 1752)
            self.assertEqual(result["fixtures_imported"], 1752)
            self.assertEqual(result["integrity"], "ok")
            print("REAL_NORMALIZED_SNAPSHOT_IMPORT=" + json.dumps(result, ensure_ascii=False, sort_keys=True))
            with sqlite3.connect(database) as conn:
                self.assertEqual(conn.execute("SELECT COUNT(*) FROM matches").fetchone()[0], 1752)
                self.assertEqual(conn.execute("SELECT COUNT(*) FROM matches m LEFT JOIN leagues l ON l.league_id=m.league_id WHERE l.league_id IS NULL").fetchone()[0], 0)
                self.assertGreater(conn.execute("SELECT COUNT(*) FROM match_observations").fetchone()[0], 0)
                self.assertGreater(conn.execute("SELECT COUNT(*) FROM match_results").fetchone()[0], 0)
                self.assertGreater(conn.execute("SELECT COUNT(*) FROM team_statistics").fetchone()[0], 0)
                self.assertEqual(conn.execute("PRAGMA foreign_key_check").fetchall(), [])


if __name__ == "__main__":
    unittest.main()
