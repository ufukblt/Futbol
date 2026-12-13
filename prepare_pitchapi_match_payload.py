#!/usr/bin/env python3
"""Split normalized PitchAPI payload into compact match-level and shot-level lanes.

The original normalized JSON remains private in /tmp for the subsequent
500-row shot batches. The Supabase match-ingest request must never include the
full shot array, which can exceed the Edge Function request-body limit.
"""
from __future__ import annotations
import argparse, json
from pathlib import Path

MAX_MATCH_PAYLOAD_BYTES = 1_500_000

def prepare_match_payload(payload: dict) -> tuple[dict, int, int]:
    if not isinstance(payload, dict):
        raise ValueError("normalized payload must be an object")
    if payload.get("schema") != "pitchapi-match-team-xg-v1":
        raise ValueError("unexpected normalized payload schema")
    matches = payload.get("matches")
    if not isinstance(matches, list) or not matches:
        raise ValueError("normalized payload has no match records")
    shots = payload.get("shots", [])
    if not isinstance(shots, list):
        raise ValueError("normalized shots must be a list")
    match_payload = {k: v for k, v in payload.items() if k != "shots"}
    encoded = json.dumps(match_payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    size = len(encoded)
    if size > MAX_MATCH_PAYLOAD_BYTES:
        raise ValueError(f"match-only payload exceeds safe limit: {size} bytes")
    return match_payload, len(shots), size

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    payload = json.loads(Path(args.input).read_text(encoding="utf-8"))
    match_payload, shot_count, size = prepare_match_payload(payload)
    Path(args.output).write_text(json.dumps(match_payload, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({
        "match_records": len(match_payload["matches"]),
        "shot_rows_retained_in_original": shot_count,
        "match_payload_bytes": size,
        "shot_array_in_match_payload": "shots" in match_payload,
        "shot_batches_use_original_payload": True,
    }))

if __name__ == "__main__":
    main()
