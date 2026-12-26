#!/usr/bin/env python3
"""Collect pinned OpenFootball scores for all five major leagues, 2014/15–2025/26.

Results-only historical cohort. It is isolated from provider xG namespaces and
the canonical workbook. Each upstream file and the normalized CSV are SHA-256
hashed; any missing season, parse failure, unexpected match count, or duplicate
match key fails closed.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
from pathlib import Path

from openfootball_historical import fetch_bytes, parse_source_text

FIRST_SEASON = 2014
LAST_SEASON = 2025
SOURCES = {
    "Premier League": ("openfootball/england", "6e4993ec11ef5f5951ad0d6406f2c98eafa57c34", "1-premierleague.txt"),
    "La Liga": ("openfootball/espana", "2a585f770010c88d2bd9875f7ab9ecbcf8a9d5dd", "1-liga.txt"),
    "Bundesliga": ("openfootball/deutschland", "c34532ab6950aa0089ef1c736ffdb8c818c3356f", "1-bundesliga.txt"),
    "Serie A": ("openfootball/italy", "a2397b0ffd9cbbb609c77950f9e496de28f4db99", "1-seriea.txt"),
    "Ligue 1": ("openfootball/europe", "63df627f3c87ce71708f016522ea236cf74332c3", None),
}
MATCHES_HEADER_RE = re.compile(r"^\s*#\s*Matches\s+(\d+)\s*$", re.IGNORECASE | re.MULTILINE)

def season_label(start: int) -> str:
    return f"{start}-{str(start + 1)[-2:]}"

def source_path(league: str, start: int) -> str:
    season = season_label(start)
    if league not in SOURCES:
        raise ValueError(f"unsupported league: {league}")
    filename = SOURCES[league][2]
    return f"france/{season}_fr1.txt" if league == "Ligue 1" else f"{season}/{filename}"

def expected_match_count(league: str, start: int) -> int:
    """Expected completed league results; Ligue 1 2019/20 ended early."""
    if league not in SOURCES or start < FIRST_SEASON or start > LAST_SEASON:
        raise ValueError(f"unsupported league-season: {league} {start}")
    if league == "Bundesliga":
        return 306
    if league in ("Premier League", "La Liga", "Serie A"):
        return 380
    if start == 2019:
        return 279
    return 306 if start >= 2023 else 380

def declared_match_count(raw_text: str) -> int | None:
    match = MATCHES_HEADER_RE.search(raw_text)
    return int(match.group(1)) if match else None

def collect(out_dir: Path, fetcher=fetch_bytes, first_season: int = FIRST_SEASON,
            last_season: int = LAST_SEASON) -> dict:
    if first_season < FIRST_SEASON or last_season > LAST_SEASON or first_season > last_season:
        raise ValueError("season range must be within 2014/15–2025/26")
    all_rows = []
    source_manifest = {}
    league_season_counts = {league: {} for league in SOURCES}

    for league, (repo, commit, _) in SOURCES.items():
        source_manifest[league] = {}
        for start in range(first_season, last_season + 1):
            season = season_label(start)
            path = source_path(league, start)
            url = f"https://raw.githubusercontent.com/{repo}/{commit}/{path}"
            raw = fetcher(url)
            raw_text = raw.decode("utf-8-sig")
            digest = hashlib.sha256(raw).hexdigest()
            rows = parse_source_text(
                raw_text, league, season_start=start, season_label=season,
            )
            expected = expected_match_count(league, start)
            declared = declared_match_count(raw_text)
            if len(rows) != expected:
                raise ValueError(
                    f"{league} {season}: expected {expected} completed results, parsed {len(rows)}"
                )
            if declared is not None and declared < expected:
                raise ValueError(
                    f"{league} {season}: source header declares {declared} fixtures, "
                    f"but {expected} completed results were expected"
                )
            all_rows.extend(rows)
            league_season_counts[league][season] = len(rows)
            source_manifest[league][season] = {
                "repository": repo, "commit": commit, "path": path, "url": url,
                "sha256": digest, "bytes": len(raw), "matches": len(rows),
                "expected_completed_matches": expected,
                "declared_scheduled_matches": declared,
                "coverage_status": "SHORTENED_SEASON_COMPLETE" if expected < (declared or expected) else "COMPLETE",
                "date_min": min(row["date"] for row in rows),
                "date_max": max(row["date"] for row in rows),
            }

    keys = [(r["date"], r["league"], r["home"], r["away"]) for r in all_rows]
    if len(keys) != len(set(keys)):
        raise ValueError("duplicate canonical match keys across multi-season cohort")

    all_rows.sort(key=lambda r: (r["date"], r["league"], r["home"], r["away"]))
    out_dir.mkdir(parents=True, exist_ok=True)
    csv_path = out_dir / "openfootball_2014_15_to_2025_26_results.csv"
    fields = ["date", "league", "home", "away", "home_goals", "away_goals", "result_status", "source", "season"]
    with csv_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(all_rows)

    manifest = {
        "schema": "openfootball-five-league-multiseason-results-v1",
        "season_start": season_label(first_season),
        "season_end": season_label(last_season),
        "seasons": [season_label(y) for y in range(first_season, last_season + 1)],
        "license": "CC0-1.0",
        "data_scope": "completed domestic league scores only; no xG, lineups, injuries, odds or pre-kickoff snapshots",
        "source_files": sum(len(v) for v in source_manifest.values()),
        "total_matches": len(all_rows),
        "league_season_counts": league_season_counts,
        "league_totals": {league: sum(counts.values()) for league, counts in league_season_counts.items()},
        "sources": source_manifest,
        "csv_file": csv_path.name,
        "csv_sha256": hashlib.sha256(csv_path.read_bytes()).hexdigest(),
    }
    (out_dir / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return manifest

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default="research_outputs/openfootball_multiseason")
    parser.add_argument("--first-season", type=int, default=FIRST_SEASON)
    parser.add_argument("--last-season", type=int, default=LAST_SEASON)
    args = parser.parse_args()
    result = collect(Path(args.out), first_season=args.first_season, last_season=args.last_season)
    print(json.dumps({
        "total_matches": result["total_matches"],
        "source_files": result["source_files"],
        "season_start": result["season_start"],
        "season_end": result["season_end"],
        "league_totals": result["league_totals"],
        "csv_sha256": result["csv_sha256"],
    }, ensure_ascii=False))

if __name__ == "__main__":
    main()
