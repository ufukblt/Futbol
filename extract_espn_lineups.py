#!/usr/bin/env python3
"""Extract only verifiable, pre-kickoff ESPN starting XIs into normalized observations.

A roster section alone is NOT a lineup. A row is emitted only when both sides have
exactly 11 unique starters, the event is still scheduled, and the snapshot was
captured before kickoff within the configured freshness window.
"""
from __future__ import annotations
import argparse
import csv
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

OBS_FIELDS = ["match_key", "source", "field", "value", "observed_at_utc",
              "evidence_status", "source_event_id", "source_url", "snapshot_sha256"]

def parse_utc(value):
    if not value:
        return None
    try:
        dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    if dt.tzinfo is None:
        return None
    return dt.astimezone(timezone.utc)

def read_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def load_verified_summary(path, record):
    expected = record.get("sha256")
    if not isinstance(expected, str) or not re.fullmatch(r"[0-9a-f]{64}", expected):
        return None, "SUMMARY_HASH_MISSING_OR_INVALID"
    raw = Path(path).read_bytes()
    actual = hashlib.sha256(raw).hexdigest()
    if actual != expected:
        return None, "SUMMARY_SHA256_MISMATCH"
    expected_bytes = record.get("bytes")
    if expected_bytes is not None and int(expected_bytes) != len(raw):
        return None, "SUMMARY_BYTE_COUNT_MISMATCH"
    try:
        return json.loads(raw.decode("utf-8")), "VERIFIED"
    except (UnicodeDecodeError, json.JSONDecodeError):
        return None, "SUMMARY_JSON_INVALID"

def extract_lineup(summary, fixture, record, max_age_hours=12):
    kickoff = parse_utc(record.get("kickoff_utc"))
    observed = parse_utc(record.get("retrieved_at_utc"))
    if kickoff is None or observed is None or not (observed < kickoff):
        return None, "NOT_PRE_KICKOFF"
    age_hours = (kickoff - observed).total_seconds() / 3600
    if age_hours > max_age_hours:
        return None, "OUTSIDE_CONFIRMATION_WINDOW"
    competitions = (summary.get("header") or {}).get("competitions") or []
    if not competitions:
        return None, "MISSING_EVENT_STATUS"
    status = (competitions[0].get("status") or {}).get("type") or {}
    if status.get("state") != "pre" or status.get("completed") is True:
        return None, "EVENT_NOT_SCHEDULED"
    sides = summary.get("rosters")
    if not isinstance(sides, list):
        return None, "ROSTERS_UNAVAILABLE"
    by_side = {}
    for side in sides:
        if not isinstance(side, dict):
            continue
        home_away = side.get("homeAway")
        players = side.get("roster")
        if home_away not in {"home", "away"} or not isinstance(players, list):
            continue
        starters = []
        seen = set()
        for player in players:
            if not isinstance(player, dict) or player.get("starter") is not True:
                continue
            athlete = player.get("athlete") or {}
            athlete_id = str(athlete.get("id") or "").strip()
            name = str(athlete.get("displayName") or athlete.get("fullName") or "").strip()
            if not athlete_id or not name or athlete_id in seen:
                return None, "INVALID_STARTER_IDENTITY"
            seen.add(athlete_id)
            starters.append({
                "athlete_id": athlete_id,
                "name": name,
                "position": (player.get("position") or {}).get("displayName"),
                "jersey": player.get("jersey"),
                "formation_place": player.get("formationPlace"),
            })
        if home_away in by_side:
            return None, "DUPLICATE_TEAM_SIDE"
        by_side[home_away] = starters
    if set(by_side) != {"home", "away"}:
        return None, "INCOMPLETE_TEAM_ROSTERS"
    if len(by_side["home"]) != 11 or len(by_side["away"]) != 11:
        return None, "NOT_EXACTLY_11_STARTERS_EACH"
    value = {
        "status": "CONFIRMED_STARTING_XI",
        "home_team": fixture.get("home_team"),
        "away_team": fixture.get("away_team"),
        "home": by_side["home"],
        "away": by_side["away"],
    }
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")), "CONFIRMED"

def build(root: Path, max_age_hours=12):
    fixtures = read_csv(root / "normalized_data" / "normalized_fixtures.csv")
    manifest = json.loads((root / "espn_summary_snapshots" / "latest.json").read_text(encoding="utf-8"))
    by_event = {}
    for fixture in fixtures:
        event_id = (fixture.get("espn_event_id") or "").strip()
        if not event_id:
            continue
        if event_id in by_event:
            raise ValueError(f"duplicate ESPN event id in normalized fixtures: {event_id}")
        by_event[event_id] = fixture
    rows, reasons = [], {}
    for record in manifest.get("records", []):
        if record.get("status") != "FETCHED":
            reasons["SUMMARY_UNAVAILABLE"] = reasons.get("SUMMARY_UNAVAILABLE", 0) + 1
            continue
        event_id = str(record.get("event_id") or "").strip()
        fixture = by_event.get(event_id)
        if fixture is None:
            reasons["FIXTURE_NOT_RECONCILED"] = reasons.get("FIXTURE_NOT_RECONCILED", 0) + 1
            continue
        summary_path = root / "espn_summary_snapshots" / record.get("snapshot_dir", "") / record["file"]
        if not summary_path.exists():
            # Current manifests store a timestamped folder at the parent of latest.json.
            folders = sorted((root / "espn_summary_snapshots").glob("20*T*Z"))
            matches = [p / record["file"] for p in folders if (p / record["file"]).exists()]
            if not matches:
                reasons["SUMMARY_FILE_MISSING"] = reasons.get("SUMMARY_FILE_MISSING", 0) + 1
                continue
            summary_path = matches[-1]
        summary, integrity_status = load_verified_summary(summary_path, record)
        if summary is None:
            reasons[integrity_status] = reasons.get(integrity_status, 0) + 1
            continue
        value, reason = extract_lineup(summary, fixture, record, max_age_hours)
        reasons[reason] = reasons.get(reason, 0) + 1
        if value is None:
            continue
        rows.append({
            "match_key": fixture["match_key"],
            "source": "espn",
            "field": "confirmed_lineup",
            "value": value,
            "observed_at_utc": record["retrieved_at_utc"],
            "evidence_status": "CONFIRMED_STARTING_XI",
            "source_event_id": event_id,
            "source_url": record.get("url", ""),
            "snapshot_sha256": record.get("sha256", ""),
        })
    return rows, reasons

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default=".")
    parser.add_argument("--max-age-hours", type=float, default=12)
    args = parser.parse_args()
    root = Path(args.root)
    rows, reasons = build(root, args.max_age_hours)
    observations_path = root / "normalized_data" / "normalized_observations.csv"
    existing = read_csv(observations_path)
    # Rebuild only this derived source/field on every run; all other observations remain untouched.
    kept = [r for r in existing if not (
        r.get("source") == "espn" and r.get("field") == "confirmed_lineup"
    )]
    combined = kept + rows
    with open(observations_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=OBS_FIELDS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(combined)
    out = root / "normalized_data" / "confirmed_lineup_observations.csv"
    with open(out, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=OBS_FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    summary = {"confirmed_lineup_matches": len(rows), "skipped_reasons": reasons,
               "max_age_hours": args.max_age_hours,
               "policy": "No roster-to-lineup inference; both sides must have exactly 11 unique starters before kickoff."}
    (root / "normalized_data" / "lineup_extraction_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
