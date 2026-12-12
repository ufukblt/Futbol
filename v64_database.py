#!/usr/bin/env python3
"""SQLite initialization, integrity verification, backup and restore helpers."""
from __future__ import annotations
import hashlib
import sqlite3
from pathlib import Path


def initialize_database(database_path, migration_path=None):
    db = Path(database_path)
    db.parent.mkdir(parents=True, exist_ok=True)
    migration = Path(migration_path) if migration_path else Path(__file__).parent / "migrations" / "001_v64_core_schema.sql"
    with sqlite3.connect(db) as conn:
        conn.execute("PRAGMA foreign_keys=ON")
        conn.executescript(migration.read_text(encoding="utf-8"))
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
