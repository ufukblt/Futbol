#!/usr/bin/env python3
"""Weekly, low-credit StrikerAPI PIT-xG readiness probe.

This deliberately stores no raw provider response and no match-level xG dataset.
It tests one recent league-stage match per competition and reports only coverage
counts. Production ingestion requires a separate private storage decision.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from urllib.request import Request, urlopen

BASE = "https://mcp.strikerapi.com/v1"
LEAGUES = {
    "Premier League": "soccer",
    "La Liga": "laliga",
    "Serie A": "seriea",
    "Bundesliga": "bundesliga",
    "Ligue 1": "ligue1",
}
SEASON = 2026


class ProviderError(RuntimeError):
    pass


def call_api(endpoint: str, params: dict, api_key: str, opener=urlopen) -> dict:
    body = json.dumps(params).encode("utf-8")
    request = Request(
        f"{BASE}/{endpoint}",
        data=body,
        headers={
            "Content-Type": "application/json",
            "x-api-key": api_key,
            "User-Agent": "FutbolModel-PIT-readiness/1.0",
        },
        method="POST",
    )
    with opener(request, timeout=30) as response:
        if response.status != 200:
            raise ProviderError(f"{endpoint}: HTTP {response.status}")
        payload = json.loads(response.read().decode("utf-8"))
    if isinstance(payload, dict) and payload.get("error"):
        raise ProviderError(f"{endpoint}: provider returned an error")
    data = payload.get("data", payload) if isinstance(payload, dict) else None
    if not isinstance(data, dict):
        raise ProviderError(f"{endpoint}: invalid response envelope")
    return data


def inspect_league(label: str, league: str, api_key: str, season: int = SEASON,
                   call=call_api) -> dict:
    status = call("get_data_status", {"league": league}, api_key)
    datasets = status.get("datasets") or []
    event_status = next((x for x in datasets if x.get("dataset") == "events"), None)

    games = call("list_games", {
        "league": league, "season": season, "stage": "league",
        "status": "final", "limit": 10,
    }, api_key)
    candidates = games.get("games") or []
    if not candidates:
        return {
            "league": label, "status": "NO_FINISHED_LEAGUE_MATCH",
            "events_dataset_status": (event_status or {}).get("status"),
            "matches_probed": 0, "shots": 0, "pit_values": 0,
            "pit_complete": False,
        }

    game = candidates[0]
    game_id = game.get("game_id")
    if not game_id:
        raise ProviderError(f"{label}: latest game has no game_id")
    events = call("get_events", {
        "league": league, "game_id": str(game_id), "kind": "shots", "limit": 300,
    }, api_key)
    shots = events.get("events") or []
    pit_count = sum(
        1 for item in shots
        if isinstance(item, dict)
        and isinstance(item.get("shot"), dict)
        and item["shot"].get("xg_point_in_time") is not None
    )
    shot_count = len(shots)
    complete = shot_count > 0 and pit_count == shot_count
    return {
        "league": label,
        "status": "PIT_COMPLETE" if complete else (
            "NO_SHOTS" if shot_count == 0 else "PIT_PARTIAL_OR_NULL"
        ),
        "events_dataset_status": (event_status or {}).get("status"),
        "events_last_updated": (event_status or {}).get("last_updated"),
        "sample_match_date": game.get("date"),
        "matches_probed": 1,
        "shots": shot_count,
        "pit_values": pit_count,
        "pit_complete": complete,
    }


def run(api_key: str, season: int = SEASON, leagues=LEAGUES) -> dict:
    if not api_key:
        raise ProviderError("STRIKERAPI_API_KEY is not configured")
    results = []
    errors = []
    for label, league in leagues.items():
        try:
            results.append(inspect_league(label, league, api_key, season))
        except Exception as exc:
            errors.append({"league": label, "error": str(exc)[:240]})
    complete = sum(1 for row in results if row["pit_complete"])
    return {
        "schema": "strikerapi-pit-readiness-v1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "season": season,
        "provider": "StrikerAPI",
        "storage_policy": "No raw provider payload or match-level xG values are persisted by this probe.",
        "credit_budget_estimate": {
            "status_calls": len(leagues),
            "fixture_calls": len(leagues),
            "shot_event_calls": len(leagues),
            "estimated_credits": len(leagues) * (1 + 2 + 10),
        },
        "leagues_probed": len(leagues),
        "leagues_pit_complete": complete,
        "results": results,
        "errors": errors,
        "status": "ALL_SAMPLED_LEAGUES_PIT_COMPLETE" if complete == len(leagues) and not errors
                  else "PIT_COVERAGE_INCOMPLETE",
        "production_approval": False,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--season", type=int, default=SEASON)
    args = parser.parse_args()
    try:
        report = run(os.environ.get("STRIKERAPI_API_KEY", ""), args.season)
    except ProviderError as exc:
        print(json.dumps({"status": "SKIPPED_OR_BLOCKED", "reason": str(exc)}))
        return 2
    output = json.dumps(report, ensure_ascii=False, indent=2)
    print(output)
    summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary_path:
        with open(summary_path, "a", encoding="utf-8") as stream:
            stream.write("## StrikerAPI PIT-xG readiness probe\n\n")
            stream.write(f"- Status: **{report['status']}**\n")
            stream.write(f"- Sampled leagues with complete PIT xG: {report['leagues_pit_complete']}/{report['leagues_probed']}\n")
            stream.write(f"- Estimated credits: {report['credit_budget_estimate']['estimated_credits']}\n\n")
            for row in report["results"]:
                stream.write(f"- {row['league']}: {row['status']} ({row['pit_values']}/{row['shots']} PIT shots)\n")
            for error in report["errors"]:
                stream.write(f"- {error['league']}: ERROR — {error['error']}\n")
    return 0 if report["status"] == "ALL_SAMPLED_LEAGUES_PIT_COMPLETE" else 1


if __name__ == "__main__":
    raise SystemExit(main())
