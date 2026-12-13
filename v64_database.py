#!/usr/bin/env python3
"""SQLite migration runner, integrity verification, backup and restore helpers."""
from __future__ import annotations
import hashlib
import hmac
import sqlite3
from datetime import datetime, timezone
from pathlib import Path


def sha256_file(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _check_connection(conn):
    result = conn.execute("PRAGMA integrity_check").fetchone()[0]
    if result != "ok":
        raise sqlite3.DatabaseError(f"database integrity check failed: {result}")
    fk_errors = conn.execute("PRAGMA foreign_key_check").fetchall()
    if fk_errors:
        raise sqlite3.DatabaseError(f"database foreign key check failed: {fk_errors[:5]}")
    return "ok"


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
            sha256 TEXT,
            applied_at_utc TEXT NOT NULL
        )""")
        columns = {row[1] for row in conn.execute("PRAGMA table_info(schema_migrations)")}
        if "sha256" not in columns:
            conn.execute("ALTER TABLE schema_migrations ADD COLUMN sha256 TEXT")
        for migration in migrations:
            name = migration.name
            digest = sha256_file(migration)
            existing = conn.execute(
                "SELECT sha256 FROM schema_migrations WHERE migration_name=?", (name,)
            ).fetchone()
            if existing:
                recorded = existing[0]
                if recorded is None:
                    # Legacy ledger upgrade: record the currently available migration hash.
                    conn.execute("UPDATE schema_migrations SET sha256=? WHERE migration_name=?",
                                 (digest, name))
                elif recorded != digest:
                    raise sqlite3.DatabaseError(f"applied migration checksum changed: {name}")
                continue
            conn.executescript(migration.read_text(encoding="utf-8"))
            conn.execute(
                "INSERT INTO schema_migrations(migration_name, sha256, applied_at_utc) VALUES (?, ?, ?)",
                (name, digest, datetime.now(timezone.utc).isoformat())
            )
            conn.commit()
        _check_connection(conn)
    return db


def _integrity(path):
    with sqlite3.connect(f"file:{Path(path).resolve()}?mode=ro", uri=True) as conn:
        return _check_connection(conn)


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


def restore_database(backup_path, destination_path, expected_sha256=None):
    backup = Path(backup_path).resolve()
    target = Path(destination_path).resolve()
    if backup == target:
        raise ValueError("restore destination must differ from backup")
    if not backup.exists():
        raise FileNotFoundError(backup)
    if expected_sha256 is not None:
        expected = str(expected_sha256).strip().lower()
        if len(expected) != 64 or any(ch not in "0123456789abcdef" for ch in expected):
            raise ValueError("expected_sha256 must be a 64-character hexadecimal digest")
        actual = sha256_file(backup)
        if not hmac.compare_digest(actual, expected):
            raise sqlite3.DatabaseError("backup SHA-256 does not match expected digest")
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
