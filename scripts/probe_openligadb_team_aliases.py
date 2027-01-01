#!/usr/bin/env python3
"""Fetch OpenLigaDB team IDs/names only; raw responses are never persisted."""
from __future__ import annotations
import argparse, json
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen

BASE = "https://api.openligadb.de"

def utc_now():
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")

def parse_team_list(payload):
    if not isinstance(payload, list):
        raise ValueError("OPENLIGADB_TEAM_RESPONSE_NOT_LIST")
    teams, seen_ids, seen_names = [], set(), set()
    for row in payload:
        if not isinstance(row, dict):
            raise ValueError("OPENLIGADB_TEAM_ROW_NOT_OBJECT")
        team_id, team_name = row.get("teamId"), row.get("teamName")
        if team_id is None or not str(team_id).strip():
            raise ValueError("OPENLIGADB_TEAM_ID_MISSING")
        if not isinstance(team_name, str) or not team_name.strip():
            raise ValueError("OPENLIGADB_TEAM_NAME_MISSING")
        team_id, team_name = str(team_id).strip(), team_name.strip()
        if team_id in seen_ids:
            raise ValueError("OPENLIGADB_DUPLICATE_TEAM_ID")
        if team_name.casefold() in seen_names:
            raise ValueError("OPENLIGADB_DUPLICATE_TEAM_NAME")
        seen_ids.add(team_id)
        seen_names.add(team_name.casefold())
        teams.append({"source_team_id": team_id, "source_team_name": team_name})
    return sorted(teams, key=lambda x: (x["source_team_name"].casefold(), x["source_team_id"]))

def fetch_teams(season_year):
    url = f"{BASE}/getavailableteams/bl1/{season_year}"
    request = Request(url, headers={"Accept":"application/json","User-Agent":"FutbolModelTeamAliasProbe/1.0"})
    with urlopen(request, timeout=30) as response:
        payload = json.loads(response.read().decode("utf-8"))
    return url, parse_team_list(payload)

def run(season_years, out_dir):
    observed, seasons = utc_now(), []
    for year in season_years:
        url, teams = fetch_teams(year)
        seasons.append({
            "season": f"{year}/{str(year + 1)[-2:]}",
            "season_year": year,
            "evidence_url": url,
            "team_count": len(teams),
            "expected_team_count": 18,
            "coverage_status": "FULL_18" if len(teams) == 18 else "PARTIAL_OR_UNEXPECTED_COUNT",
            "teams": teams,
        })
    summary = {"source_id":"openligadb_bundesliga","league_id":"league:deu:bundesliga",
               "observed_at_utc":observed,"seasons":seasons,"raw_payloads_retained":False}
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir/"sanitized_summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    return summary

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--seasons",nargs="+",type=int,default=[2024,2025,2026])
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    summary=run(args.seasons,args.out)
    for season in summary["seasons"]:
        print(f"{season['season']}: {season['team_count']} OpenLigaDB teams ({season['coverage_status']})")

if __name__=="__main__":
    main()
