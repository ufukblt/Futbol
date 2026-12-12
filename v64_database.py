#!/usr/bin/env python3
"""SQLite initialization, integrity verification, backup and restore helpers."""
from __future__ import annotations
import hashlib
import sqlite3
from pathlib import Path


def initialize_database(database_path, migration_path=None):
    db = Path(database_path)
    db.parent.mkdir(parents=True, exist_ok=True)
    migration_root = Path(migration_path) if migration_path else Path(__file__).parent / "migrations"
    migrations = [migration_root] if migration_root.is_file() else sorted(migration_root.glob("*.sql"))
    if not migrations:
        raise FileNotFoundError(f"no SQL migrations found in {migration_root}")
    with sqlite3.connect(db) as conn:
        conn.execute("PRAGMA foreign_keys=ON")
        conn.execute("""CREATE TABLE IF NOT EXISTS schema_migrations (
            migration_name TEXT PRIMARY KEY,
            applied_at_utc TEXT NOT NULL
        )""")
        for migration in migrations:
            name = migration.name
            exists = conn.execute(
                "SELECT 1 FROM schema_migrations WHERE migration_name=?", (name,)
            ).fetchone()
            if exists:
                continue
            conn.executescript(migration.read_text(encoding="utf-8"))
            conn.execute(
                "INSERT INTO schema_migrations(migration_name, applied_at_utc) VALUES (?, strftime('%Y-%m-%dT%H:%M:%fZ','now'))",
                (name,)
            )
        result = conn.execute("PRAGMA integrity_check").fetchone()[0]
        if result != "ok":
            raise sqlite3.DatabaseError(f"database integrity check failed: {result}")
    return db

def _integrity(path):
    with sqlite3.connect(f"file:{Path(path).resolve()}?mode=ro", uri=True) as conn:
        result = conn.execute("PRAGMA integrity_check").fetchone()[0]
        if result != "ok":
            raise sqlite3.DatabaseError(f"database integrity check failed: {result}")
        return result


def sha256_file(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def backup_database(source_path, backup_path):
    source = Path(source_path).resolve()
    target = Path(backup_path).resolve()
    if source == target:
        raise ValueError("backup destination must differ from source")
    if not source.exists():
        raise FileNotFoundError(source)
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_name(target.name + ".partial")
    if temporary.exists():
        temporary.unlink()
    try:
        with sqlite3.connect(f"file:{source}?mode=ro", uri=True) as src:
            with sqlite3.connect(temporary) as dst:
                src.backup(dst)
        _integrity(temporary)
        temporary.replace(target)
    except Exception:
        if temporary.exists():
            temporary.unlink()
        raise
    return {"path": str(target), "sha256": sha256_file(target), "integrity": "ok"}


def restore_database(backup_path, destination_path):
    backup = Path(backup_path).resolve()
    target = Path(destination_path).resolve()
    if backup == target:
        raise ValueError("restore destination must differ from backup")
    if not backup.exists():
        raise FileNotFoundError(backup)
    _integrity(backup)
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_name(target.name + ".restore-partial")
    if temporary.exists():
        temporary.unlink()
    try:
        with sqlite3.connect(f"file:{backup}?mode=ro", uri=True) as src:
            with sqlite3.connect(temporary) as dst:
                src.backup(dst)
        _integrity(temporary)
        temporary.replace(target)
    except Exception:
        if temporary.exists():
            temporary.unlink()
        raise
    return {"path": str(target), "sha256": sha256_file(target), "integrity": "ok"}
