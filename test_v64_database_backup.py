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
            restored = restore_database(backup["path"], root / "restored.sqlite", expected_sha256=backup["sha256"])
            self.assertEqual(backup["integrity"], "ok")
            self.assertEqual(restored["integrity"], "ok")
            with sqlite3.connect(restored["path"]) as conn:
                row = conn.execute("SELECT display_name FROM leagues WHERE league_id='PL'").fetchone()
                self.assertEqual(row, ("Premier League",))

    def test_all_migrations_are_applied_and_recorded(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = initialize_database(Path(tmp) / "schema.sqlite")
            with sqlite3.connect(source) as conn:
                applied = {row[0] for row in conn.execute(
                    "SELECT migration_name FROM schema_migrations")}
                self.assertIn("001_v64_core_schema.sql", applied)
                self.assertIn("002_v64_team_player_referee_stats.sql", applied)
                hashes = conn.execute("SELECT COUNT(*) FROM schema_migrations WHERE length(sha256)=64").fetchone()[0]
                self.assertEqual(hashes, len(applied))
                tables = {row[0] for row in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'")}
                self.assertTrue({"team_statistics", "player_statistics",
                                 "referee_assignments"}.issubset(tables))


    def test_applied_migration_checksum_change_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            migration = root / "001_test.sql"
            migration.write_text("CREATE TABLE sample (id INTEGER PRIMARY KEY);", encoding="utf-8")
            db = initialize_database(root / "test.sqlite", migration)
            migration.write_text("CREATE TABLE sample (id INTEGER PRIMARY KEY, value TEXT);", encoding="utf-8")
            with self.assertRaisesRegex(sqlite3.DatabaseError, "checksum changed"):
                initialize_database(db, migration)

    def test_backup_refuses_to_overwrite_source_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = initialize_database(Path(tmp) / "source.sqlite")
            with self.assertRaises(ValueError):
                backup_database(source, source)

    def test_restore_rejects_valid_sqlite_with_wrong_expected_sha256(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = initialize_database(root / "source.sqlite")
            backup = backup_database(source, root / "backup.sqlite")
            with self.assertRaisesRegex(sqlite3.DatabaseError, "SHA-256"):
                restore_database(backup["path"], root / "restored.sqlite", expected_sha256="0" * 64)
            self.assertFalse((root / "restored.sqlite").exists())

    def test_restore_rejects_malformed_expected_sha256(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = initialize_database(root / "source.sqlite")
            backup = backup_database(source, root / "backup.sqlite")
            with self.assertRaisesRegex(ValueError, "64-character"):
                restore_database(backup["path"], root / "restored.sqlite", expected_sha256="not-a-hash")

    def test_restore_rejects_corrupt_backup(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "bad.sqlite"
            bad.write_bytes(b"not a sqlite database")
            with self.assertRaises(sqlite3.DatabaseError):
                restore_database(bad, Path(tmp) / "restored.sqlite")


if __name__ == "__main__":
    unittest.main()
