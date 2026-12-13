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

def parse_build_summary(payload: bytes, now=None, max_age_hours=72):
    """Validate upstream build time; download time alone never establishes freshness."""
    now = now or datetime.now(timezone.utc)
    data = json.loads(payload.decode("utf-8-sig"))
    if data.get("season") != SEASON:
        raise ValueError("upstream build summary season mismatch")
    stamp = data.get("generated_utc")
    try:
        generated = datetime.fromisoformat(str(stamp).replace("Z", "+00:00"))
    except (TypeError, ValueError) as exc:
        raise ValueError("upstream generated_utc is missing or invalid") from exc
    if generated.tzinfo is None or generated.utcoffset() is None:
        raise ValueError("upstream generated_utc must include timezone")
    age = (now - generated.astimezone(timezone.utc)).total_seconds() / 3600
    if age < -5/60:
        status = "FUTURE"
    elif age <= max_age_hours:
        status = "FRESH"
    else:
        status = "STALE"
    leagues = {}
    for item in data.get("leagues", []):
        if isinstance(item, dict) and item.get("folder"):
            leagues[str(item["folder"]).rstrip("/").split("/")[-1]] = {
                "latest_result_date": item.get("latest"),
                "results_count": item.get("results"),
                "fixtures_count": item.get("fixtures"),
            }
    return {
        "generated_at_utc": generated.astimezone(timezone.utc).isoformat().replace("+00:00", "Z"),
        "age_hours": round(age, 2),
        "freshness_status": status,
        "sha256": hashlib.sha256(payload).hexdigest(),
        "league_summary": leagues,
    }

def main() -> int:
    now = datetime.now(timezone.utc)
    stamp = now.strftime("%Y%m%dT%H%M%SZ")
    day_dir = OUT / stamp
    day_dir.mkdir(parents=True, exist_ok=False)
    records = []
    summary_meta = {"freshness_status": "UNKNOWN", "generated_at_utc": None,
                    "age_hours": None, "sha256": None, "league_summary": {}}
    summary_error = None
    try:
        summary_payload = fetch("https://raw.githubusercontent.com/oladeeayo/open-matchday/master/build_summary.json")
        summary_meta = parse_build_summary(summary_payload, now)
        (day_dir / "build_summary.json").write_bytes(summary_payload)
    except Exception as exc:
        summary_error = f"{type(exc).__name__}: {exc}"[:400]
    for league, folder in LEAGUES.items():
        for kind in ("fixtures", "results", "goals"):
            url = f"{BASE}/{folder}/{kind}_{SEASON}.csv"
            league_meta = summary_meta.get("league_summary", {}).get(folder, {})
            item = {"league": league, "dataset": kind, "url": url,
                    "retrieved_at_utc": now.isoformat(), "snapshot_dir": stamp, "status": "UNAVAILABLE",
                    "upstream_build_generated_at_utc": summary_meta.get("generated_at_utc"),
                    "upstream_build_age_hours": summary_meta.get("age_hours"),
                    "upstream_build_freshness_status": summary_meta.get("freshness_status", "UNKNOWN"),
                    "upstream_build_summary_sha256": summary_meta.get("sha256"),
                    "upstream_latest_result_date": league_meta.get("latest_result_date"),
                    "upstream_results_count": league_meta.get("results_count"),
                    "upstream_fixtures_count": league_meta.get("fixtures_count")}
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
        "upstream_build_summary": {**summary_meta, "error": summary_error},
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
