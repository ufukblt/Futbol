#!/usr/bin/env python3
"""Create private, hash-addressed CC0 OpenFootball result snapshots by league."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

LEAGUES = ["Premier League", "La Liga", "Bundesliga", "Serie A", "Ligue 1"]
IDENTITY = "2014_15_to_2025_26"


def canonical_payload(payload):
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True,
                     separators=(",", ":")).encode("utf-8")
    return raw.decode("utf-8"), hashlib.sha256(raw).hexdigest(), len(raw)


def build(csv_path: Path, manifest_path: Path, out: Path, now=None):
    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None:
        raise ValueError("now must be timezone-aware")
    manifest_raw = manifest_path.read_bytes()
    manifest = json.loads(manifest_raw.decode("utf-8"))
    if manifest.get("schema") != "openfootball-five-league-multiseason-results-v1" or manifest.get("license") != "CC0-1.0":
        raise ValueError("OpenFootball manifest must be the pinned five-league CC0 cohort")
    csv_raw = csv_path.read_bytes()
    csv_hash = hashlib.sha256(csv_raw).hexdigest()
    if csv_hash != manifest.get("csv_sha256"):
        raise ValueError("OpenFootball CSV hash does not match source manifest")
    with csv_path.open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    required = {"date", "league", "home", "away", "home_goals", "away_goals", "season"}
    if not rows or not required.issubset(rows[0]):
        raise ValueError("OpenFootball CSV schema incomplete")
    if any(row["source"] != "OpenFootball" for row in rows):
        raise ValueError("unexpected non-OpenFootball row in CC0 history")
    if len(rows) != manifest.get("total_matches") or sum(manifest.get("league_totals", {}).values()) != len(rows):
        raise ValueError("OpenFootball CSV total does not match pinned source manifest")
    out.mkdir(parents=True, exist_ok=True)
    retrieved_ms = int(now.astimezone(timezone.utc).timestamp() * 1000)
    retrieved = datetime.fromtimestamp(retrieved_ms / 1000, timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")
    snapshots = []
    source_ids = {}
    counts = {}
    for league in LEAGUES:
        league_rows = [row for row in rows if row["league"] == league]
        expected = manifest.get("league_totals", {}).get(league)
        if not league_rows or len(league_rows) != expected:
            raise ValueError(f"{league}: CSV row count differs from manifest")
        source_info = manifest.get("sources", {}).get(league)
        if not isinstance(source_info, dict):
            raise ValueError(f"{league}: pinned source manifest missing")
        payload = {
            "schema": "openfootball-cc0-league-results-v1",
            "license": "CC0-1.0",
            "league": league,
            "identity": IDENTITY,
            "source_manifest_sha256": hashlib.sha256(manifest_raw).hexdigest(),
            "source_csv_sha256": csv_hash,
            "pinned_source_files": source_info,
            "results": league_rows,
        }
        canonical, digest, size = canonical_payload(payload)
        if size > 1_000_000:
            raise ValueError(f"{league}: private snapshot exceeds 1 MB ingest limit")
        identity = IDENTITY
        source_id = f"openfootball_results:{identity}:{retrieved_ms}:{digest}"
        snapshots.append({
            "endpoint": "openfootball_results",
            "league": league,
            "identity": identity,
            "kickoff_utc": None,
            "retrieved_at_utc": retrieved,
            "request_params": {
                "license": "CC0-1.0",
                "source_manifest_sha256": hashlib.sha256(manifest_raw).hexdigest(),
                "source_csv_sha256": csv_hash,
                "season_start": manifest.get("season_start"),
                "season_end": manifest.get("season_end"),
            },
            "http_status": 200,
            "credits_charged": 0,
            "canonical_payload": canonical,
            "payload_sha256": digest,
            "payload_bytes": size,
        })
        source_ids[league] = source_id
        counts[league] = len(league_rows)
    ingest = {"schema": "strikerapi-private-snapshots-v1", "snapshots": snapshots}
    (out / "ingest_payload.json").write_text(json.dumps(ingest, ensure_ascii=False), encoding="utf-8")
    result = {
        "schema": "openfootball-private-source-snapshots-v1",
        "identity": IDENTITY,
        "license": "CC0-1.0",
        "retrieved_at_utc": retrieved,
        "snapshot_time_ms": retrieved_ms,
        "manifest_sha256": hashlib.sha256(manifest_raw).hexdigest(),
        "csv_sha256": csv_hash,
        "snapshots": [{"league": league, "source_snapshot_id": source_ids[league],
                       "payload_sha256": next(s["payload_sha256"] for s in snapshots if s["league"] == league),
                       "payload_bytes": next(s["payload_bytes"] for s in snapshots if s["league"] == league),
                       "rows": counts[league]} for league in LEAGUES],
        "total_rows": sum(counts.values()),
        "raw_payloads_private": True,
    }
    (out / "manifest.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False))
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv", required=True)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    build(Path(args.csv), Path(args.manifest), Path(args.out))


if __name__ == "__main__":
    main()
