#!/usr/bin/env python3
"""Merge private Supabase PitchAPI history with the latest collector window.

The merged file is private runner-local input for point-in-time features and
forecast drafts. It is never committed or uploaded as a public artifact.
"""
from __future__ import annotations
import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

HEX = set("0123456789abcdef")

def parse_ts(value):
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        d = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if d.tzinfo is None:
            return None
        return d.astimezone(timezone.utc)
    except Exception:
        return None

def normalize_row(row, now):
    if not isinstance(row, dict):
        return None, "NOT_OBJECT"
    match_id = str(row.get("match_id") or "").strip()
    if not match_id:
        return None, "MISSING_MATCH_ID"
    if row.get("xg_complete") is not True:
        return None, "XG_INCOMPLETE"
    if row.get("score_complete") is not True:
        return None, "SCORE_INCOMPLETE"
    if row.get("status") not in ("finished", "ended", "full_time"):
        return None, "NOT_FINISHED"
    observed = parse_ts(row.get("observed_at_utc"))
    if observed is None:
        return None, "INVALID_OBSERVED_AT"
    if observed > now:
        return None, "OBSERVED_IN_FUTURE"
    kickoff = parse_ts(row.get("time_utc"))
    if kickoff is None:
        date = str(row.get("date") or "")[:10]
        raw_time = str(row.get("time_utc") or "").strip()
        if date and raw_time:
            kickoff = parse_ts(date + "T" + raw_time + ("Z" if not raw_time.endswith("Z") and "+" not in raw_time else ""))
            if kickoff:
                row = dict(row)
                row["time_utc"] = kickoff.isoformat().replace("+00:00", "Z")
    if kickoff is None or kickoff >= now:
        return None, "INVALID_OR_FUTURE_KICKOFF"
    hashes = (row.get("shot_payload_sha256"), row.get("match_payload_sha256"))
    if not all(isinstance(h, str) and len(h) == 64 and set(h.lower()) <= HEX for h in hashes):
        return None, "INVALID_SOURCE_HASH"
    for field in ("league", "date", "home_team", "away_team", "home_team_id", "away_team_id"):
        if not str(row.get(field) or "").strip():
            return None, "MISSING_" + field.upper()
    for field in ("home_xg", "away_xg", "home_goals", "away_goals"):
        if row.get(field) is None:
            return None, "MISSING_" + field.upper()
    row = dict(row)
    row["match_id"] = match_id
    row["observed_at_utc"] = observed.isoformat().replace("+00:00", "Z")
    row["time_utc"] = kickoff.isoformat().replace("+00:00", "Z")
    return row, None

def merge(current_path: Path, history_path: Path):
    current = json.loads(current_path.read_text(encoding="utf-8"))
    history = json.loads(history_path.read_text(encoding="utf-8"))
    for name, payload in (("current", current), ("history", history)):
        if payload.get("schema") != "pitchapi-match-team-xg-v1":
            raise ValueError(f"Unsupported {name} schema")
        if not isinstance(payload.get("matches"), list):
            raise ValueError(f"{name} matches missing")
    now = datetime.now(timezone.utc)
    chosen = {}
    rejected = {}
    source_counts = {"history": 0, "current": 0}
    versions = {}
    history_conflict_rows = [
        item for item in history.get("rejections", [])
        if isinstance(item, dict) and item.get("reason") == "PAYLOAD_HASH_CONFLICT_QUARANTINED"
    ]
    history_conflict_ids = {
        str(item.get("match_id")) for item in history_conflict_rows if item.get("match_id")
    }
    history_revision_resolutions = [
        item for item in history.get("revision_resolutions", [])
        if isinstance(item, dict) and item.get("decision") == "LATEST_VERSION_VERIFIED_BY_EXACT_HASH_SHOT_COUNTS_AND_XG"
    ]
    for source_name, payload in (("history", history), ("current", current)):
        for raw in payload["matches"]:
            if isinstance(raw, dict) and str(raw.get("match_id") or "") in history_conflict_ids:
                continue
            row, reason = normalize_row(raw, now)
            if reason:
                rejected[reason] = rejected.get(reason, 0) + 1
                continue
            source_counts[source_name] += 1
            key = row["match_id"]
            observed = parse_ts(row["observed_at_utc"])
            previous = chosen.get(key)
            if previous:
                version_map = versions.setdefault(key, {})
                for version in (previous, {"row": row, "source": source_name}):
                    version_row = version["row"]
                    version_key = f'{version_row["shot_payload_sha256"]}:{version_row["match_payload_sha256"]}'
                    version_map.setdefault(version_key, {
                        "shot_payload_sha256": version_row["shot_payload_sha256"],
                        "match_payload_sha256": version_row["match_payload_sha256"],
                        "source": version["source"],
                        "observed_at_utc": version_row["observed_at_utc"],
                    })
                old_observed = parse_ts(previous["row"]["observed_at_utc"])
                if observed < old_observed:
                    continue
                if observed == old_observed and source_name == "history":
                    continue
            chosen[key] = {"row": row, "source": source_name}
    conflict_ids = history_conflict_ids | {match_id for match_id, version_map in versions.items() if len(version_map) > 1}
    # Fail closed: never select one side of a changed provider payload without
    # a provider revision chain. Conflicted matches stay out of feature history.
    merged = [v["row"] for match_id, v in chosen.items() if match_id not in conflict_ids]
    merged.sort(key=lambda r: (r["date"], r["league"], r["home_team"], r["away_team"], r["match_id"]))
    conflict_details = []
    for match_id, version_map in versions.items():
        if len(version_map) <= 1:
            continue
        conflict_details.append({
            "match_id": match_id,
            "versions": sorted(version_map.values(), key=lambda x: x["observed_at_utc"]),
            "decision": "QUARANTINED_NO_VERSION_SELECTED",
        })
    for item in history_conflict_rows:
        match_id = str(item.get("match_id"))
        conflict_details.append({
            "match_id": match_id,
            "versions": item.get("conflicting_versions", []),
            "decision": "QUARANTINED_BY_PRIVATE_HISTORY_READER",
        })
    conflict_details.sort(key=lambda x: x["match_id"])
    conflicts = len(conflict_ids)
    payload = {
        "schema": "pitchapi-match-team-xg-v1",
        "created_at_utc": now.isoformat().replace("+00:00", "Z"),
        "source_window": {
            "history": history.get("source_window"),
            "current": current.get("source_window"),
            "merge_rule": "fail closed: exclude any match_id with differing shot or match payload hashes; no version selected",
        },
        "matches_normalized": len(merged),
        "matches_rejected": sum(rejected.values()) + len(conflict_ids),
        "matches": merged,
        "shots": [],
        "rejections": [{"match_id": match_id, "reason": "PAYLOAD_HASH_CONFLICT_QUARANTINED"} for match_id in sorted(conflict_ids)],
        "merge_summary": {
            "history_rows_accepted": source_counts["history"],
            "current_rows_accepted": source_counts["current"],
            "merged_unique_matches": len(merged),
            "duplicate_match_ids_collapsed": source_counts["history"] + source_counts["current"] - len(merged),
            "payload_hash_conflict_match_ids": conflicts,
            "payload_hash_conflicts": conflict_details,
            "quarantined_match_count": len(conflict_ids),
            "quarantined_match_ids": sorted(conflict_ids),
            "rejected_rows_by_reason": rejected,
            "source": "private_supabase_history_plus_current_pitchapi_collector",
            "history_reader_quarantined_match_ids": sorted(history_conflict_ids),
            "verified_payload_revision_match_ids": len({str(item.get("match_id")) for item in history_revision_resolutions}),
            "verified_payload_revision_audits": history_revision_resolutions,
        },
    }
    return payload

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--current", required=True)
    ap.add_argument("--history", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    payload = merge(Path(args.current), Path(args.history))
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(payload["merge_summary"], ensure_ascii=False))
    if payload["matches_normalized"] < 15:
        raise SystemExit("Insufficient merged PitchAPI history; forecast feature build blocked.")

if __name__ == "__main__":
    main()
