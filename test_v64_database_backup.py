import sqlite3
import tempfile
import unittest
from pathlib import Path

from v64_database import initialize_database, backup_database, restore_database


class V64DatabaseBackupTests(unittest.TestCase):
    def test_backup_restore_roundtrip_preserves_schema_and_rows(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = initialize_database(root / "source.sqlite")
            with sqlite3.connect(source) as conn:
                conn.execute("INSERT INTO leagues VALUES ('PL','Premier League','GB','2026-12-13T00:00:00Z')")
            backup = backup_database(source, root / "backups" / "daily.sqlite")
            restored = restore_database(backup["path"], root / "restored.sqlite")
            self.assertEqual(backup["integrity"], "ok")
            self.assertEqual(restored["integrity"], "ok")
            with sqlite3.connect(restored["path"]) as conn:
                row = conn.execute("SELECT display_name FROM leagues WHERE league_id='PL'").fetchone()
                self.assertEqual(row, ("Premier League",))

    def test_backup_refuses_to_overwrite_source_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = initialize_database(Path(tmp) / "source.sqlite")
            with self.assertRaises(ValueError):
                backup_database(source, source)

    def test_restore_rejects_corrupt_backup(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "bad.sqlite"
            bad.write_bytes(b"not a sqlite database")
            with self.assertRaises(sqlite3.DatabaseError):
                restore_database(bad, Path(tmp) / "restored.sqlite")


if __name__ == "__main__":
    unittest.main()
