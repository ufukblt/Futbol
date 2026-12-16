#!/usr/bin/env python3
"""Estimate whether a season-wide StrikerAPI shot-map call can return league-only PIT shots."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

from strikerapi_collector import post

LEAGUE_SLUGS = {"Bundesliga": "bundesliga"}


def summarize(payload):
    data = payload.get("data", payload) if isinstance(payload, dict) else {}
    shots = data.get("shots") if isinstance(data, dict) else None
    if not isinstance(shots, list):
        return {
            "response_keys": sorted(data.keys()) if isinstance(data, dict) else [],
            "shots_returned": None, "distinct_games": None,
            "pit_xg_nonnull": None, "date_min": None, "date_max": None,
            "model_version": data.get("model_version") if isinstance(data, dict) else None,
            "shot_coverage": data.get("shot_coverage") if isinstance(data, dict) else None,
            "estimate_only_response": True,
        }
    games = {str(x.get("game_id")) for x in shots if x.get("game_id") is not None}
    dates = [str(x.get("date")) for x in shots if x.get("date")]
    pit = sum(1 for x in shots if isinstance(x.get("xg_point_in_time"), (int, float)))
    teams = {str(x.get("team_id")) for x in shots if x.get("team_id") is not None}
    return {
        "response_keys": sorted(data.keys()), "shots_returned": len(shots),
        "distinct_games": len(games), "distinct_teams": len(teams),
        "pit_xg_nonnull": pit, "date_min": min(dates) if dates else None,
        "date_max": max(dates) if dates else None,
        "model_version": data.get("model_version"),
        "shot_coverage": data.get("shot_coverage"),
        "estimate_only_response": False,
    }


def probe(api_key, league="Bundesliga", season=2025, caller=post):
    if not api_key:
        raise ValueError("STRIKERAPI_API_KEY is required")
    slug = LEAGUE_SLUGS[league]
    params = {"league": slug, "season": season, "include_shots": True, "estimate_only": True}
    payload, status, headers = caller("get_shot_map", params, api_key)
    if status != 200:
        raise RuntimeError(f"HTTP_{status}")
    result = {
        "league": league, "season": season, "request_params": params,
        "credits_remaining_header": next((v for k, v in (headers or {}).items()
            if str(k).lower() in ("x-credits-remaining", "credits-remaining", "x-credit-balance")), None),
        **summarize(payload),
        "raw_payload_logged": False,
    }
    print(json.dumps(result, ensure_ascii=False))
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--league", choices=LEAGUE_SLUGS, default="Bundesliga")
    parser.add_argument("--season", type=int, default=2025)
    args = parser.parse_args()
    probe(os.environ.get("STRIKERAPI_API_KEY", ""), args.league, args.season)


if __name__ == "__main__":
    main()
