#!/usr/bin/env python3
"""Recompute SHA-256 for every immutable local forecast lock JSON file.

An empty local lock directory is NOT a hash-integrity failure: production
forecast locks may live in a remote append-only store and must not be copied
into this public repository. In that case report HOLD / NOT_APPLICABLE and
exit successfully so the daily workflow is not falsely marked failed.
"""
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

def audit(root: Path = LOCK_DIR):
    files = sorted(p for p in Path(root).glob("*.json") if p.name != "latest_run.json")
    passed, failed = [], []
    for path in files:
        try:
            ok, detail = verify(path)
        except Exception as exc:
            ok, detail = False, "UNREADABLE_OR_INVALID_JSON:" + type(exc).__name__
        (passed if ok else failed).append((path.name, detail))
    if not files:
        status = "NOT_APPLICABLE_NO_LOCAL_LOCK_FILES"
        decision = "HOLD"
    elif failed:
        status = "INTEGRITY_FAILURE"
        decision = "HOLD"
    else:
        status = "VERIFIED"
        decision = "PASS"
    return {
        "schema": "forecast-lock-hash-audit-v2",
        "scope": "local_public_repository_files_only",
        "files_checked": len(files),
        "passed": len(passed),
        "failed": len(failed),
        "failures": [{"file": n, "detail": d} for n, d in failed[:50]],
        "status": status,
        "decision": decision
    }

def main():
    result = audit()
    print(json.dumps(result, ensure_ascii=False))
    # Empty local files are a valid non-applicable state, not a failed hash.
    # Actual malformed or mismatched local records remain a hard failure.
    return 1 if result["status"] == "INTEGRITY_FAILURE" else 0

if __name__ == "__main__":
    sys.exit(main())
