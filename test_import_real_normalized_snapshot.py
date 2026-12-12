import csv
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
        # Prefer the current run's freshly reconciled adapter output. The committed
        # legacy normalized_data snapshot predates canonical IDs and must not be
        # silently accepted by the strict importer.
        candidates = [
            root / "normalized_data_v64_ci",
            root / "normalized_data",
        ]
        selected = None
        for folder in candidates:
            fixtures = folder / "normalized_fixtures.csv"
            observations = folder / "normalized_observations.csv"
            if not fixtures.exists() or not observations.exists():
                continue
            with fixtures.open(encoding="utf-8-sig", newline="") as stream:
                fields = set(next(csv.reader(stream), []))
            if {"canonical_match_id", "home_team_id", "away_team_id", "season_id"}.issubset(fields):
                selected = (fixtures, observations)
                break
        if selected is None:
            self.skipTest("no normalized snapshot with canonical match/team IDs is available")

        fixtures, observations = selected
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
                self.assertEqual(conn.execute("SELECT COUNT(*) FROM match_observations WHERE internal_row_id IS NULL OR internal_row_id = ''").fetchone()[0], 0)
                self.assertEqual(conn.execute("SELECT COUNT(*) FROM match_observations WHERE source_record_id LIKE 'derived:%'").fetchone()[0], 0)
                self.assertEqual(conn.execute("SELECT COUNT(*) FROM match_results WHERE internal_row_id IS NULL OR source_record_ids_json IS NULL").fetchone()[0], 0)
                self.assertEqual(conn.execute("SELECT COUNT(*) FROM team_statistics WHERE internal_row_id IS NULL OR source_record_ids_json IS NULL").fetchone()[0], 0)
                self.assertEqual(conn.execute("SELECT COUNT(*) FROM match_observations WHERE event_at_utc IS NULL").fetchone()[0], 0)
                self.assertGreater(conn.execute("SELECT COUNT(*) FROM match_results").fetchone()[0], 0)
                self.assertGreater(conn.execute("SELECT COUNT(*) FROM team_statistics").fetchone()[0], 0)
                self.assertEqual(conn.execute("PRAGMA foreign_key_check").fetchall(), [])


if __name__ == "__main__":
    unittest.main()
