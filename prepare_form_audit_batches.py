#!/usr/bin/env python3
"""Prepare hash-verified Form-only post-match audits for private Supabase ingestion."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from forecast_locker import canonical, utc

FORM_MODEL_VERSION = "form-v1-last5-chronological-freshness-guard"
FORM_SCOPE = "FORM_ONLY_UNTIL_XG_SOURCE_IS_POINT_IN_TIME_AND_RIGHTS_CLEARED"
SCHEMA = "form-post-match-audits-v1"

def sha256_json(value: dict) -> str:
    return hashlib.sha256(canonical(value)).hexdigest()

def validate_audit(audit: dict, lock: dict) -> None:
    if audit.get("forecast_id") != lock.get("forecast_id"):
        raise ValueError("forecast_id mismatch")
    if lock.get("model_version") != FORM_MODEL_VERSION:
        raise ValueError("not a Form-only lock")
    if audit.get("locked_record_sha256") != lock.get("record_sha256"):
        raise ValueError("locked_record_sha256 mismatch")

    lock_unhashed = dict(lock)
    stored_lock_hash = lock_unhashed.pop("record_sha256", None)
    if not stored_lock_hash or sha256_json(lock_unhashed) != stored_lock_hash:
        raise ValueError("locked forecast hash verification failed")

    audit_unhashed = dict(audit)
    stored_audit_hash = audit_unhashed.pop("audit_sha256", None)
    if not stored_audit_hash or sha256_json(audit_unhashed) != stored_audit_hash:
        raise ValueError("post-match audit hash verification failed")

    predictions = lock.get("predictions") or {}
    if predictions.get("form") is None or predictions.get("xg") is not None or predictions.get("harman50") is not None:
        raise ValueError("Form-only prediction scope mismatch")
    quality = lock.get("data_quality") or {}
    if quality.get("model_scope") != FORM_SCOPE or str(quality.get("same_day_history_excluded")).lower() != "true":
        raise ValueError("Form-only data-quality guard missing")
    snapshots = lock.get("source_snapshot_ids")
    if not isinstance(snapshots, list) or len(snapshots) < 3:
        raise ValueError("fewer than three source snapshot IDs")

    actual = audit.get("actual_result") or {}
    if actual.get("source") != "ESPN" or str(actual.get("source_event_id")) != str(lock.get("source_event_id")):
        raise ValueError("actual result source/event mismatch")
    for field in ("home", "away"):
        score = actual.get(field)
        if isinstance(score, bool) or not isinstance(score, int) or score < 0 or score > 30:
            raise ValueError(f"invalid actual {field} score")
    if audit.get("note") != "Audit only. Locked prediction is not modified.":
        raise ValueError("unexpected audit note")

    cutoff = utc(lock["input_cutoff_utc"])
    created = utc(lock["created_at_utc"])
    locked = utc(lock["locked_at_utc"])
    kickoff = utc(lock["kickoff_utc"])
    snapshot_at = utc(actual["source_snapshot_created_at_utc"])
    audited_at = utc(audit["audited_at_utc"])
    if not cutoff <= created <= locked < kickoff <= snapshot_at <= audited_at:
        raise ValueError("invalid lock/kickoff/snapshot/audit timestamp order")

def prepare(lock_root: Path, audit_root: Path, out_dir: Path, batch_size: int = 50) -> dict:
    if not 1 <= batch_size <= 100:
        raise ValueError("batch_size must be between 1 and 100")
    out_dir.mkdir(parents=True, exist_ok=True)
    audits = []
    skipped_non_form = []
    rejected = []
    for path in sorted(audit_root.glob("*.json")):
        if path.name == "latest_run.json":
            continue
        try:
            audit = json.loads(path.read_text(encoding="utf-8"))
            forecast_id = str(audit.get("forecast_id") or "")
            lock_path = lock_root / f"{forecast_id}.json"
            if not lock_path.exists():
                skipped_non_form.append({"file": path.name, "reason": "LOCK_FILE_NOT_FOUND"})
                continue
            lock = json.loads(lock_path.read_text(encoding="utf-8"))
            if lock.get("model_version") != FORM_MODEL_VERSION:
                skipped_non_form.append({"file": path.name, "reason": "NON_FORM_MODEL"})
                continue
            validate_audit(audit, lock)
            audits.append(audit)
        except Exception as exc:
            rejected.append({"file": path.name, "reason": f"{type(exc).__name__}: {exc}"})

    if rejected:
        raise ValueError(json.dumps({"rejected_form_audits": rejected}, ensure_ascii=False))

    batches = []
    for offset in range(0, len(audits), batch_size):
        payload = {"schema": SCHEMA, "audits": audits[offset:offset + batch_size]}
        path = out_dir / f"form-audit-batch-{len(batches):03d}.json"
        path.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        batches.append(path.name)

    result = {"schema": "form-post-match-audit-batch-manifest-v1",
        "prepared_audits": len(audits), "skipped_non_form": skipped_non_form,
        "rejected": rejected, "batch_size": batch_size, "batches": batches}
    (out_dir / "manifest.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    return result

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--lock-root", default="forecast_locks")
    parser.add_argument("--audit-root", default="post_match_audits")
    parser.add_argument("--out", required=True)
    parser.add_argument("--batch-size", type=int, default=50)
    args = parser.parse_args()
    result = prepare(Path(args.lock_root), Path(args.audit_root), Path(args.out), args.batch_size)
    print(json.dumps(result, ensure_ascii=False))
    if result["rejected"]:
        raise SystemExit(2)

if __name__ == "__main__":
    main()
