#!/usr/bin/env python3
"""Keyless daily snapshot collector for the five major European leagues.
Source: open-matchday (informational/non-commercial; attribution required).
Fixtures, results and goal-event CSVs are collected where published. Missing fields remain blank.
No xG, lineups, injuries, odds, or player availability are inferred.
"""
from __future__ import annotations
import csv, hashlib, json
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "data_snapshots"
SEASON = "2627"
BRANCH = "master"
BASE = f"https://raw.githubusercontent.com/oladeeayo/open-matchday/{BRANCH}/data"
LEAGUES = {
    "Premier League": "ENG_1_premier-league",
    "La Liga": "ESP_1_la-liga",
    "Bundesliga": "GER_1_bundesliga",
    "Serie A": "ITA_1_serie-a",
    "Ligue 1": "FRA_1_ligue-1",
}

def fetch(url: str) -> bytes:
    req = Request(url, headers={"User-Agent": "FutbolModel-FreeSnapshot/1.0"})
    with urlopen(req, timeout=30) as response:
        if response.status != 200:
            raise RuntimeError(f"HTTP {response.status}")
        return response.read()

def parse_csv(payload: bytes) -> tuple[list[str], int]:
    text = payload.decode("utf-8-sig")
    rows = csv.DictReader(text.splitlines())
    if not rows.fieldnames:
        raise ValueError("CSV header missing")
    return list(rows.fieldnames), sum(1 for _ in rows)

def main() -> int:
    now = datetime.now(timezone.utc)
    stamp = now.strftime("%Y%m%dT%H%M%SZ")
    day_dir = OUT / stamp
    day_dir.mkdir(parents=True, exist_ok=False)
    records = []
    for league, folder in LEAGUES.items():
        for kind in ("fixtures", "results", "goals"):
            url = f"{BASE}/{folder}/{kind}_{SEASON}.csv"
            item = {"league": league, "dataset": kind, "url": url,
                    "retrieved_at_utc": now.isoformat(), "snapshot_dir": stamp, "status": "UNAVAILABLE"}
            try:
                payload = fetch(url)
                fields, row_count = parse_csv(payload)
                filename = f"{folder}_{kind}_{SEASON}.csv"
                (day_dir / filename).write_bytes(payload)
                item.update({"status": "FETCHED", "file": filename,
                             "rows": row_count, "columns": fields,
                             "bytes": len(payload),
                             "sha256": hashlib.sha256(payload).hexdigest()})
            except Exception as exc:
                item["error"] = f"{type(exc).__name__}: {exc}"[:400]
            records.append(item)
    fetched = sum(x["status"] == "FETCHED" for x in records)
    manifest = {
        "schema": "futbol-free-snapshot-v1", "created_at_utc": now.isoformat(),
        "season": "2026/27", "source": "open-matchday", "source_branch": BRANCH,
        "source_license_note": "Informational/non-commercial use; attribution required. Review upstream disclaimer before reuse or redistribution.",
        "coverage": {"leagues": list(LEAGUES), "datasets_per_league": ["fixtures", "results", "goals"]},
        "counts": {"expected_files": 15, "fetched_files": fetched, "unavailable_files": 15-fetched},
        "records": records,
        "excluded_fields": ["xG", "lineups", "injuries", "odds", "player_availability"],
        "policy": "Blank/missing values remain missing; no inferred values; no historical prediction is modified.",
    }
    p = day_dir / "manifest.json"
    p.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    OUT.mkdir(exist_ok=True)
    (OUT / "latest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"snapshot": str(day_dir), "fetched": fetched, "unavailable": 15-fetched}, ensure_ascii=False))
    return 0 if fetched else 2

if __name__ == "__main__":
    raise SystemExit(main())
