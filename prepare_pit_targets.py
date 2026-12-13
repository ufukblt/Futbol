#!/usr/bin/env python3
"""Select one upcoming, independently reconciled fixture per major league for a private PIT probe."""
from __future__ import annotations

import argparse
import csv
from datetime import datetime, timedelta, timezone
from pathlib import Path

LEAGUES = ("Premier League", "La Liga", "Serie A", "Bundesliga", "Ligue 1")
REQUIRED = {
    "league", "kickoff_utc", "home_team", "away_team",
    "is_completed", "espn_reconciliation_eligible", "espn_event_id",
}


def parse_utc(value):
    try:
        stamp = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    if stamp.tzinfo is None:
        return None
    return stamp.astimezone(timezone.utc)


def prepare(fixtures_path, output_path, now=None, min_lead_hours=0.25):
    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None:
        raise ValueError("now must be timezone-aware")
    cutoff = now.astimezone(timezone.utc) + timedelta(hours=min_lead_hours)
    with open(fixtures_path, encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        rows = list(reader)
        missing = REQUIRED - set(reader.fieldnames or [])
    if missing:
        raise ValueError(f"normalized fixture CSV missing columns: {sorted(missing)}")

    eligible = []
    for row in rows:
        if row.get("league") not in LEAGUES:
            continue
        if str(row.get("is_completed", "")).strip().casefold() not in {"false", "0", "no"}:
            continue
        if str(row.get("espn_reconciliation_eligible", "")).strip().casefold() not in {"true", "1", "yes"}:
            continue
        if not str(row.get("espn_event_id", "")).strip():
            continue
        home = (row.get("home_team") or "").strip()
        away = (row.get("away_team") or "").strip()
        kickoff = parse_utc(row.get("kickoff_utc"))
        if not home or not away or home.casefold() == away.casefold() or kickoff is None:
            continue
        if kickoff <= cutoff:
            continue
        eligible.append((kickoff, row))

    chosen = {}
    for league in LEAGUES:
        candidates = sorted(
            (item for item in eligible if item[1]["league"] == league),
            key=lambda item: item[0],
        )
        if not candidates:
            raise ValueError(f"no upcoming ESPN-reconciled fixture available for {league}")
        kickoff, row = candidates[0]
        chosen[league] = {
            "date": kickoff.date().isoformat(),
            "league": league,
            "home_team": row["home_team"].strip(),
            "away_team": row["away_team"].strip(),
        }

    teams = [(league, row["home_team"].casefold()) for league, row in chosen.items()]
    teams += [(league, row["away_team"].casefold()) for league, row in chosen.items()]
    if len(teams) != len(set(teams)):
        raise ValueError("selected fixture slate repeats a target club within a league")

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fields = ["date", "league", "home_team", "away_team"]
    with output_path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        for league in LEAGUES:
            writer.writerow(chosen[league])

    return {
        "schema": "private-pit-targets-v1",
        "leagues_selected": len(chosen),
        "unique_target_clubs": len(teams),
        "target_fixtures": len(chosen),
        "min_lead_hours": min_lead_hours,
        "output": str(output_path),
        "status": "READY" if len(chosen) == 5 else "INCOMPLETE",
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--fixtures", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--min-lead-hours", type=float, default=0.25)
    args = parser.parse_args()
    if args.min_lead_hours < 0:
        parser.error("--min-lead-hours cannot be negative")
    print(prepare(args.fixtures, args.out, min_lead_hours=args.min_lead_hours))


if __name__ == "__main__":
    main()
