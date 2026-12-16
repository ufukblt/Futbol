#!/usr/bin/env python3
"""Recompute SHA-256 for every immutable local forecast lock JSON file."""
from __future__ import annotations
import hashlib, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LOCK_DIR = ROOT / "forecast_locks"

def canonical(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")

def verify(path: Path):
    record = json.loads(path.read_text(encoding="utf-8"))
    stored = record.get("record_sha256")
    if not isinstance(stored, str) or len(stored) != 64:
        return False, "MISSING_OR_INVALID_HASH"
    unhashed = dict(record)
    unhashed.pop("record_sha256", None)
    actual = hashlib.sha256(canonical(unhashed)).hexdigest()
    return actual == stored, actual

def main():
    files = sorted(p for p in LOCK_DIR.glob("*.json") if p.name not in {"latest_run.json", "rights_cleared_latest_run.json"})
    passed, failed = [], []
    for path in files:
        ok, detail = verify(path)
        (passed if ok else failed).append((path.name, detail))
    print(json.dumps({
        "schema": "forecast-lock-hash-audit-v1",
        "files_checked": len(files),
        "passed": len(passed),
        "failed": len(failed),
        "failures": [{"file": n, "detail": d} for n, d in failed[:50]],
        "decision": "PASS" if files and not failed else "HOLD"
    }, ensure_ascii=False))
    return 0 if files and not failed else 1

if __name__ == "__main__":
    sys.exit(main())
