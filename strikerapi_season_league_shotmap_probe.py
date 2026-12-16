#!/usr/bin/env python3
"""Budget-capped, per-game StrikerAPI PIT shot-map collector.

The API does not accept an unfiltered season-wide get_shot_map request.
This collector first lists completed league fixtures, selects only fixtures
explicitly marked full shot coverage, then queries each selected game_id.
Raw payloads are sent only to the private Supabase ingest endpoint.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path

from strikerapi_collector import post

LEAGUES = {
    "Bundesliga": "bundesliga",
    "Premier League": "soccer",
    "La Liga": "laliga",
    "Serie A": "seriea",
    "Ligue 1": "ligue1",
}
COSTS = {"get_data_status": 1, "list_games": 2, "get_shot_map": 10}


def unwrap(payload):
    if isinstance(payload, dict) and isinstance(payload.get("data"), dict):
        return payload["data"]
    return payload if isinstance(payload, dict) else {}


def canonical_payload(payload):
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True,
                     separators=(",", ":")).encode("utf-8")
    return raw.decode("utf-8"), hashlib.sha256(raw).hexdigest(), len(raw)


def remaining_credits(headers):
    for key, value in (headers or {}).items():
        if str(key).lower() in ("x-credits-remaining", "credits-remaining", "x-credit-balance"):
            try:
                return int(value)
            except (TypeError, ValueError):
                return None
    return None


def final_game_rows(payload):
    games = unwrap(payload).get("games")
    if not isinstance(games, list):
        raise ValueError("list_games response missing data.games array")
    selected = []
    seen = set()
    for game in games:
        if not isinstance(game, dict) or str(game.get("status", "")).lower() != "final":
            continue
        game_id = str(game.get("game_id") or "").strip()
        home = game.get("home") or {}
        away = game.get("away") or {}
        if (not game_id or game_id in seen or home.get("score") is None or
                away.get("score") is None or game.get("shot_coverage") != "full"):
            continue
        starts = game.get("starts_at")
        try:
            parsed = datetime.fromisoformat(str(starts).replace("Z", "+00:00"))
            if parsed.tzinfo is None:
                continue
        except (TypeError, ValueError):
            continue
        seen.add(game_id)
        selected.append({
            "game_id": game_id,
            "date": str(game.get("date") or parsed.date().isoformat()),
            "starts_at": parsed.astimezone(timezone.utc).isoformat(),
            "home": str(home.get("name") or ""),
            "away": str(away.get("name") or ""),
            "home_team_id": str(home.get("team_id") or ""),
            "away_team_id": str(away.get("team_id") or ""),
            "home_score": home.get("score"),
            "away_score": away.get("score"),
            "shot_coverage_from_list_games": game.get("shot_coverage"),
        })
    return sorted(selected, key=lambda x: (x["starts_at"], x["game_id"]), reverse=True)


def shotmap_summary(payload, expected_game_id):
    data = unwrap(payload)
    shots = data.get("shots")
    if not isinstance(shots, list):
        shots = []
    games = {str(x.get("game_id")) for x in shots
             if isinstance(x, dict) and x.get("game_id") is not None}
    teams = {str(x.get("team_id")) for x in shots
             if isinstance(x, dict) and x.get("team_id") is not None}
    pit = sum(1 for x in shots if isinstance(x, dict) and
              isinstance(x.get("xg_point_in_time"), (int, float)) and
              not isinstance(x.get("xg_point_in_time"), bool))
    coverage = data.get("shot_coverage")
    exact_game = games == {str(expected_game_id)}
    complete = (coverage == "full" and exact_game and len(teams) == 2 and
                len(shots) > 0 and pit == len(shots))
    return {
        "game_id": str(expected_game_id),
        "shot_coverage": coverage,
        "shots_returned": len(shots),
        "distinct_games": len(games),
        "distinct_teams": len(teams),
        "pit_xg_nonnull": pit,
        "pit_xg_null": len(shots) - pit,
        "model_eligible": complete,
        "model_version": data.get("model_version"),
        "shots_total": data.get("shots_total"),
        "totals_pit_xg": (data.get("totals") or {}).get("xg_point_in_time"),
    }


def collect(api_key, out: Path, max_credits=200, reserve_credits=300,
            season=2026, max_games_per_league=3, caller=post, exclude_game_ids=None):
    if not api_key:
        raise ValueError("STRIKERAPI_API_KEY is required")
    if max_credits < 1 or reserve_credits < 0 or max_games_per_league < 0:
        raise ValueError("Invalid credit or per-league limits")
    out.mkdir(parents=True, exist_ok=True)
    snapshots, league_stats, errors = [], {}, []
    spent, remaining, stop_reason = 0, None, None
    budget_limit = max_credits
    excluded = {str(x) for x in (exclude_game_ids or [])}

    def call(endpoint, league, identity, params):
        nonlocal spent, remaining, stop_reason
        cost = COSTS[endpoint]
        if spent + cost > budget_limit:
            stop_reason = "PER_RUN_CREDIT_CAP"
            return None
        if remaining is not None and remaining - cost < reserve_credits:
            stop_reason = "PIT_CREDIT_RESERVE_PROTECTED"
            return None
        stamp = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        try:
            payload, status, headers = caller(endpoint, params, api_key)
        except RuntimeError as exc:
            errors.append({"endpoint": endpoint, "league": league, "identity": identity,
                           "error": str(exc)[:300]})
            stop_reason = "API_CALL_FAILED"
            return None
        if status != 200:
            errors.append({"endpoint": endpoint, "league": league, "identity": identity,
                           "error": f"HTTP_{status}"})
            stop_reason = "API_NON_200"
            return None
        canonical, digest, size = canonical_payload(payload)
        snapshots.append({
            "endpoint": endpoint, "league": league, "identity": identity,
            "kickoff_utc": None, "retrieved_at_utc": stamp,
            "request_params": params, "http_status": status,
            "credits_charged": cost, "canonical_payload": canonical,
            "payload_sha256": digest, "payload_bytes": size,
        })
        spent += cost
        remaining = remaining_credits(headers)
        if remaining is None:
            stop_reason = "CREDIT_HEADER_MISSING_STOPPED"
        return payload

    status_payload = call("get_data_status", None, "all_datasets", {})
    if status_payload is None or remaining is None:
        stop_reason = stop_reason or "DATA_STATUS_UNAVAILABLE"
    else:
        initial_balance = remaining + COSTS["get_data_status"]
        budget_limit = min(max_credits, max(0, initial_balance - reserve_credits))
        if budget_limit < spent + COSTS["list_games"]:
            stop_reason = "PIT_CREDIT_RESERVE_PROTECTED"
        else:
            for league, slug in LEAGUES.items():
                params = {"league": slug, "season": season, "stage": "league",
                          "status": "final", "limit": 200}
                listing = call("list_games", league, f"{season}_{slug}_finals", params)
                if listing is None:
                    break
                try:
                    candidates = final_game_rows(listing)
                except ValueError as exc:
                    errors.append({"endpoint": "list_games", "league": league,
                                   "error": str(exc)})
                    stop_reason = "LIST_GAMES_SCHEMA_INVALID"
                    break
                candidates = [game for game in candidates if game["game_id"] not in excluded]
                chosen = candidates[:max_games_per_league]
                stats = {
                    "completed_games_with_full_shot_coverage": len(candidates),
                    "selected_games": len(chosen),
                    "shotmap_requests": 0,
                    "model_eligible_games": 0,
                    "games": [],
                }
                for game in chosen:
                    payload = call("get_shot_map", league, game["game_id"],
                                   {"game_id": game["game_id"], "league": slug,
                                    "include_shots": True})
                    if payload is None:
                        break
                    stats["shotmap_requests"] += 1
                    result = shotmap_summary(payload, game["game_id"])
                    stats["games"].append({**game, **result})
                    stats["model_eligible_games"] += int(result["model_eligible"])
                league_stats[league] = stats
                if stop_reason in ("API_CALL_FAILED", "API_NON_200",
                                   "CREDIT_HEADER_MISSING_STOPPED",
                                   "PIT_CREDIT_RESERVE_PROTECTED", "PER_RUN_CREDIT_CAP"):
                    break

    ingest = {"schema": "strikerapi-private-snapshots-v1", "snapshots": snapshots}
    (out / "ingest_payload.json").write_text(
        json.dumps(ingest, ensure_ascii=False), encoding="utf-8")
    summary = {
        "schema": "strikerapi-per-game-pit-shotmap-v1",
        "season": season,
        "season_label": f"{season}-{str(season + 1)[-2:]}",
        "max_games_per_league": max_games_per_league,
        "max_credits": max_credits,
        "reserve_credits": reserve_credits,
        "estimated_credits_used": spent,
        "provider_credits_remaining": remaining,
        "stop_reason": stop_reason,
        "snapshot_count": len(snapshots),
        "league_stats": league_stats,
        "errors": errors,
        "semantics": "Per-game get_shot_map only; list_games restricts to completed top-flight league fixtures and only fixtures marked full shot coverage are requested. Model eligibility additionally requires full response coverage, exactly the requested game_id, both teams, and PIT xG on every returned shot. No season-only unfiltered shot-map requests.",
        "raw_payloads_private": True,
    }
    (out / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False))
    return summary


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True)
    parser.add_argument("--max-credits", type=int, default=200)
    parser.add_argument("--reserve-credits", type=int, default=300)
    parser.add_argument("--season", type=int, default=2026)
    parser.add_argument("--max-games-per-league", type=int, default=3)
    parser.add_argument("--exclude-game-ids-file")
    args = parser.parse_args()
    excluded = []
    if args.exclude_game_ids_file:
        index_payload = json.loads(Path(args.exclude_game_ids_file).read_text(encoding="utf-8"))
        excluded = index_payload.get("identities", []) if isinstance(index_payload, dict) else index_payload
        if not isinstance(excluded, list):
            raise ValueError("exclude-game-ids file must contain an identities array")
    result = collect(
        os.environ.get("STRIKERAPI_API_KEY", ""), Path(args.out),
        args.max_credits, args.reserve_credits, args.season,
        args.max_games_per_league, exclude_game_ids=excluded,
    )
    if not result["league_stats"] and result["stop_reason"] != "PIT_CREDIT_RESERVE_PROTECTED":
        raise SystemExit(2)


if __name__ == "__main__":
    main()
