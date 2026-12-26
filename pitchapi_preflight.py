#!/usr/bin/env python3
"""Classify PitchAPI shot coverage without mistaking upcoming fixtures for schema failures."""
from __future__ import annotations
import json
from collections import Counter, defaultdict
from pathlib import Path

FINISHED_STATUSES = {"finished", "ended", "full_time"}

def _read_record(root: Path, record: dict):
    path = root / "raw" / (record["source_key"].replace("/", "__").replace(":", "_") + ".json")
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None

def summarize_shot_coverage(root: Path, manifest: dict) -> dict:
    records = manifest.get("records", [])
    by_key = {r.get("source_key"): r for r in records if isinstance(r, dict)}
    shot_records = [r for r in records if isinstance(r, dict) and str(r.get("source_key", "")).endswith("/shots")]
    completed_ids = set()
    for key, record in by_key.items():
        if not key.startswith("matches/") or key.endswith("/shots"):
            continue
        match_id = key.split("/")[1]
        payload = _read_record(root, record)
        data = payload.get("data") if isinstance(payload, dict) else None
        status = data.get("status") if isinstance(data, dict) else None
        if isinstance(status, str) and status.strip().casefold() in FINISHED_STATUSES:
            completed_ids.add(match_id)

    status_counts = Counter(str(r.get("http_status")) for r in shot_records)
    valid_payloads = shots_total = xg_nonnull = 0
    team_shots = defaultdict(lambda: {"shots": 0, "xg": 0.0, "xg_nonnull": 0})
    for record in shot_records:
        key = str(record.get("source_key", ""))
        match_id = key.split("/")[1] if key.startswith("matches/") else ""
        if match_id not in completed_ids or record.get("http_status") != 200:
            continue
        payload = _read_record(root, record)
        data = payload.get("data") if isinstance(payload, dict) else None
        periods = data.get("periods") if isinstance(data, dict) else None
        if not isinstance(periods, list):
            continue
        valid_payloads += 1
        for period in periods:
            shots = period.get("shots") if isinstance(period, dict) else None
            if not isinstance(shots, list):
                continue
            for shot in shots:
                if not isinstance(shot, dict):
                    continue
                shots_total += 1
                team_id = shot.get("team_id")
                xg = shot.get("expected_goals")
                if team_id:
                    team_shots[team_id]["shots"] += 1
                if xg is not None and not isinstance(xg, bool):
                    try:
                        value = float(xg)
                    except (TypeError, ValueError):
                        continue
                    if value < 0:
                        continue
                    xg_nonnull += 1
                    if team_id:
                        team_shots[team_id]["xg"] += value
                        team_shots[team_id]["xg_nonnull"] += 1
    return {
        "shots_endpoint_responses": len(shot_records),
        "shots_endpoint_http_status_counts": dict(status_counts),
        "completed_matches_seen": len(completed_ids),
        "valid_period_grouped_shot_payloads": valid_payloads,
        "shots_returned": shots_total,
        "shots_with_nonnull_expected_goals": xg_nonnull,
        "teams_with_shot_data": len(team_shots),
    }
