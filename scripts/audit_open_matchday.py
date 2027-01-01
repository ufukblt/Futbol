#!/usr/bin/env python3
"""Audit Open-Matchday five-league result CSVs without persisting raw provider data.

Example:
  python scripts/audit_open_matchday.py --output /tmp/open-matchday-audit.json

Only Python's standard library is required. The default source ref is pinned to a
specific upstream commit; change --ref deliberately when auditing a new snapshot.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import math
import urllib.request
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

REPOSITORY = "oladeeayo/open-matchday"
DEFAULT_REF = "50636d7ac71b48885728c395d62ecc861f0c5164"
LEAGUES = {
    "Premier League": "ENG_1_premier-league",
    "La Liga": "ESP_1_la-liga",
    "Bundesliga": "GER_1_bundesliga",
    "Serie A": "ITA_1_serie-a",
    "Ligue 1": "FRA_1_ligue-1",
}


def fetch_bytes(url: str, timeout: int = 30) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": "Futbol-V75-audit/1.0"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        if response.status != 200:
            raise RuntimeError(f"HTTP {response.status} for {url}")
        return response.read()


def numeric_summary(values: list[str], column: str) -> dict:
    present = [v for v in values if v.strip() != ""]
    parsed = []
    invalid = []
    for raw in present:
        try:
            value = float(raw)
        except ValueError:
            invalid.append(raw)
            continue
        if not math.isfinite(value):
            invalid.append(raw)
        else:
            parsed.append(value)
    return {
        "nonempty": len(present),
        "missing": len(values) - len(present),
        "invalid_or_nonfinite": len(invalid),
        "negative": sum(v < 0 for v in parsed),
        "above_10": sum(v > 10 for v in parsed),
        "min": min(parsed) if parsed else None,
        "max": max(parsed) if parsed else None,
        "column": column,
    }


def audit_csv(raw: bytes, league: str, folder: str, ref: str, retrieved: datetime) -> dict:
    text = raw.decode("utf-8-sig", errors="strict")
    reader = csv.DictReader(io.StringIO(text, newline=""))
    if not reader.fieldnames:
        raise ValueError(f"{league}: missing CSV header")
    required = {"date", "time", "home", "away", "ft_home", "ft_away", "ft_result"}
    missing_columns = sorted(required - set(reader.fieldnames))
    if missing_columns:
        raise ValueError(f"{league}: missing required columns: {missing_columns}")

    rows = list(reader)
    keys = []
    bad_scores = 0
    result_mismatch = 0
    for row in rows:
        keys.append((row.get("date", ""), row.get("home", ""), row.get("away", "")))
        try:
            home_goals = int(row["ft_home"])
            away_goals = int(row["ft_away"])
            if home_goals < 0 or away_goals < 0:
                bad_scores += 1
            expected = "H" if home_goals > away_goals else "A" if home_goals < away_goals else "D"
            if row.get("ft_result") != expected:
                result_mismatch += 1
        except (TypeError, ValueError):
            bad_scores += 1

    xg_columns = ("home_xg", "away_xg", "home_xgot", "away_xgot", "home_xa", "away_xa")
    xg = {}
    for column in xg_columns:
        if column in reader.fieldnames:
            xg[column] = numeric_summary([r.get(column, "") or "" for r in rows], column)

    paired_xg = 0
    if "home_xg" in reader.fieldnames and "away_xg" in reader.fieldnames:
        paired_xg = sum(bool(r.get("home_xg", "").strip()) and bool(r.get("away_xg", "").strip()) for r in rows)

    dates = sorted(r.get("date", "") for r in rows if r.get("date", ""))
    sources = {}
    for row in rows:
        source = row.get("source") or "MISSING"
        sources[source] = sources.get(source, 0) + 1

    return {
        "league": league,
        "path": f"data/{folder}/results_2627.csv",
        "url": f"https://raw.githubusercontent.com/{REPOSITORY}/{ref}/data/{folder}/results_2627.csv",
        "retrieved_at_utc": retrieved.astimezone(timezone.utc).isoformat(),
        "retrieved_at_istanbul": retrieved.astimezone(ZoneInfo("Europe/Istanbul")).isoformat(),
        "byte_length": len(raw),
        "computed_sha256": hashlib.sha256(raw).hexdigest(),
        "rows": len(rows),
        "header_columns": len(reader.fieldnames),
        "duplicate_composite_keys": len(keys) - len(set(keys)),
        "missing_date": sum(not r.get("date") for r in rows),
        "missing_home": sum(not r.get("home") for r in rows),
        "missing_away": sum(not r.get("away") for r in rows),
        "missing_time": sum(not r.get("time") for r in rows),
        "invalid_scores": bad_scores,
        "full_time_result_mismatch": result_mismatch,
        "date_min": dates[0] if dates else None,
        "date_max": dates[-1] if dates else None,
        "source_counts": sources,
        "paired_xg_matches": paired_xg,
        "xg": xg,
        "penalty_and_shootout_separation": "NOT_TESTABLE_FROM_RESULTS_CSV",
        "shot_level_xg": "NOT_PRESENT_IN_THIS_FILE",
        "point_in_time_pre_match_eligibility": "UNVERIFIED",
        "license_status": "RIGHTS_UNVERIFIED",
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--ref", default=DEFAULT_REF, help="immutable upstream commit SHA")
    parser.add_argument("--output", default="open_matchday_audit.json")
    parser.add_argument("--timeout", type=int, default=30)
    args = parser.parse_args()

    audits = []
    for league, folder in LEAGUES.items():
        url = f"https://raw.githubusercontent.com/{REPOSITORY}/{args.ref}/data/{folder}/results_2627.csv"
        raw = fetch_bytes(url, timeout=args.timeout)
        retrieved = datetime.now(timezone.utc)
        audits.append(audit_csv(raw, league, folder, args.ref, retrieved))

    generated = datetime.now(timezone.utc)
    report = {
        "source": REPOSITORY,
        "source_ref": args.ref,
        "generated_at_utc": generated.isoformat(),
        "generated_at_istanbul": generated.astimezone(ZoneInfo("Europe/Istanbul")).isoformat(),
        "raw_files_persisted": False,
        "leagues": audits,
        "interpretation": {
            "git_blob_sha_is_not_sha256": True,
            "xg_coverage_is_not_a_quality_or_permission_certificate": True,
            "no_pre_match_observation_is_inferred_from_results_rows": True,
        },
    }
    with open(args.output, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2, sort_keys=True)
        handle.write("\n")
    print(json.dumps({"output": args.output, "leagues": len(audits), "rows": sum(x["rows"] for x in audits)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
