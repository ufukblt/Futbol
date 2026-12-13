#!/usr/bin/env python3
"""Verify every persisted raw payload against its manifest SHA-256 before normalization."""
from __future__ import annotations
import argparse
import hashlib
import json
import re
from pathlib import Path


def raw_path(root: Path, source_key: str) -> Path:
    safe = source_key.replace("/", "__").replace(":", "_")
    return root / "raw" / f"{safe}.json"


def verify(snapshot: Path) -> dict:
    manifest_path = snapshot / "manifest.json"
    if not manifest_path.is_file():
        raise FileNotFoundError(f"manifest missing: {manifest_path}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    records = manifest.get("records")
    if not isinstance(records, list) or not records:
        raise ValueError("manifest records missing or empty")
    seen = set()
    verified = 0
    missing = []
    invalid = []
    mismatches = []
    byte_mismatches = []
    for record in records:
        if not isinstance(record, dict):
            invalid.append({"source_key": None, "reason": "RECORD_NOT_OBJECT"})
            continue
        key = record.get("source_key")
        digest = record.get("sha256")
        if not isinstance(key, str) or not key:
            invalid.append({"source_key": key, "reason": "SOURCE_KEY_INVALID"})
            continue
        if key in seen:
            invalid.append({"source_key": key, "reason": "DUPLICATE_SOURCE_KEY"})
            continue
        seen.add(key)
        if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
            invalid.append({"source_key": key, "reason": "SHA256_FORMAT_INVALID"})
            continue
        path = raw_path(snapshot, key)
        if not path.is_file():
            missing.append(key)
            continue
        raw = path.read_bytes()
        actual = hashlib.sha256(raw).hexdigest()
        if actual != digest:
            mismatches.append({"source_key": key, "expected": digest, "actual": actual})
            continue
        expected_bytes = record.get("bytes")
        if expected_bytes is not None and expected_bytes != len(raw):
            byte_mismatches.append({"source_key": key, "expected": expected_bytes, "actual": len(raw)})
            continue
        verified += 1
    result = {
        "schema": "pitchapi-raw-manifest-integrity-v1",
        "records_total": len(records),
        "records_verified": verified,
        "missing_raw_payloads": len(missing),
        "sha256_mismatches": len(mismatches),
        "byte_count_mismatches": len(byte_mismatches),
        "invalid_manifest_records": len(invalid),
        "collector_errors": len(manifest.get("errors", [])),
        "integrity_pass": (verified == len(records) and not missing and not mismatches
                           and not byte_mismatches and not invalid),
        "samples": {
            "missing": missing[:5],
            "sha256_mismatches": mismatches[:5],
            "byte_count_mismatches": byte_mismatches[:5],
            "invalid_records": invalid[:5],
        },
    }
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--snapshot", required=True)
    args = parser.parse_args()
    result = verify(Path(args.snapshot))
    print(json.dumps(result, ensure_ascii=False))
    if not result["integrity_pass"]:
        raise SystemExit("RAW_MANIFEST_INTEGRITY_FAILED")


if __name__ == "__main__":
    main()
