#!/usr/bin/env python3
"""Fetch prior-season StrikerAPI team xG aggregates without touching PIT data."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path

from strikerapi_collector import post

LEAGUES = {
    "Premier League": "soccer",
    "La Liga": "laliga",
    "Bundesliga": "bundesliga",
    "Serie A": "seriea",
    "Ligue 1": "ligue1",
}
COSTS = {"get_data_status": 1, "get_team_stats": 5}


def canonical_payload(payload):
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return raw.decode("utf-8"), hashlib.sha256(raw).hexdigest(), len(raw)


def remaining_credits(headers):
    for key, value in (headers or {}).items():
        if str(key).lower() in ("x-credits-remaining", "credits-remaining", "x-credit-balance"):
            try:
                return int(value)
            except (TypeError, ValueError):
                return None
    return None


def team_stats_summary(payload):
    data = payload.get("data", payload) if isinstance(payload, dict) else {}
    teams = data.get("teams") if isinstance(data, dict) else None
    if not isinstance(teams, list):
        raise ValueError("get_team_stats response missing data.teams[]")
    seen = set()
    complete = 0
    xg_for_count = 0
    xg_against_count = 0
    games_total = 0
    for team in teams:
        if not isinstance(team, dict):
            continue
        team_id = str(team.get("team_id") or team.get("id") or "").strip()
        if not team_id or team_id in seen:
            raise ValueError("team stats response has missing or duplicate team_id")
        seen.add(team_id)
        xgf = team.get("xg_for")
        xga = team.get("xg_against")
        if isinstance(xgf, (int, float)) and not isinstance(xgf, bool):
            xg_for_count += 1
        if isinstance(xga, (int, float)) and not isinstance(xga, bool):
            xg_against_count += 1
        if (isinstance(xgf, (int, float)) and not isinstance(xgf, bool) and
                isinstance(xga, (int, float)) and not isinstance(xga, bool)):
            complete += 1
        games = team.get("games", team.get("matches", 0))
        if isinstance(games, (int, float)) and not isinstance(games, bool):
            games_total += int(games)
    return {
        "teams_returned": len(teams), "teams_with_xg_for": xg_for_count,
        "teams_with_xg_against": xg_against_count,
        "teams_with_both_xg_fields": complete, "sum_games_reported": games_total,
    }


def collect(api_key, out: Path, max_credits=26, reserve_credits=50,
            season=2025, last=5, caller=post):
    if not api_key:
        raise ValueError("STRIKERAPI_API_KEY is required")
    if max_credits < 1 or reserve_credits < 0 or last < 1:
        raise ValueError("invalid credit or last-match limit")
    out.mkdir(parents=True, exist_ok=True)
    now = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    snapshots, errors, league_summaries = [], [], {}
    spent = 0
    remaining = None
    stop_reason = None

    def call(endpoint, league, identity, params):
        nonlocal spent, remaining, stop_reason
        cost = COSTS[endpoint]
        if spent + cost > max_credits:
            stop_reason = "PER_RUN_CREDIT_CAP"
            return None
        if remaining is not None and remaining - cost < reserve_credits:
            stop_reason = "PIT_XG_CREDIT_RESERVE_PROTECTED"
            return None
        retrieved = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        try:
            payload, status, headers = caller(endpoint, params, api_key)
        except RuntimeError as exc:
            errors.append({"endpoint": endpoint, "league": league, "error": str(exc)[:300]})
            stop_reason = "API_CALL_FAILED"
            return None
        if status != 200:
            errors.append({"endpoint": endpoint, "league": league, "error": f"HTTP_{status}"})
            stop_reason = "API_NON_200"
            return None
        canonical, digest, size = canonical_payload(payload)
        snapshots.append({
            "endpoint": endpoint, "league": league, "identity": identity,
            "kickoff_utc": None, "retrieved_at_utc": retrieved,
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
        allowed_total = min(max_credits, max(0, initial_balance - reserve_credits))
        if allowed_total < spent:
            stop_reason = "PIT_XG_CREDIT_RESERVE_PROTECTED"
        else:
            for league, slug in LEAGUES.items():
                if spent + COSTS["get_team_stats"] > allowed_total:
                    stop_reason = "PER_RUN_CREDIT_CAP"
                    break
                if remaining is None or remaining - COSTS["get_team_stats"] < reserve_credits:
                    stop_reason = "PIT_XG_CREDIT_RESERVE_PROTECTED"
                    break
                params = {"season": season, "league": slug, "last": last}
                payload = call("get_team_stats", league, f"{season}_{slug}_last{last}", params)
                if payload is None:
                    break
                try:
                    league_summaries[league] = team_stats_summary(payload)
                except ValueError as exc:
                    errors.append({"endpoint": "get_team_stats", "league": league, "error": str(exc)})
                    stop_reason = "TEAM_STATS_SCHEMA_INVALID"
                    break
                if remaining is None:
                    break

    ingest = {"schema": "strikerapi-private-snapshots-v1", "snapshots": snapshots}
    (out / "ingest_payload.json").write_text(json.dumps(ingest, ensure_ascii=False), encoding="utf-8")
    summary = {
        "schema": "strikerapi-prior-season-xg-probe-v1",
        "created_at_utc": now, "season": season, "season_label": f"{season}-{str(season+1)[-2:]}",
        "last_matches_per_team": last, "max_credits": max_credits,
        "reserve_credits": reserve_credits, "estimated_credits_used": spent,
        "provider_credits_remaining": remaining, "stop_reason": stop_reason,
        "snapshot_count": len(snapshots), "league_stats": league_summaries,
        "errors": errors, "payload_hashes": [
            {"league": x["league"], "identity": x["identity"], "sha256": x["payload_sha256"], "bytes": x["payload_bytes"]}
            for x in snapshots
        ],
        "semantics": "Season 2025-26 team-level per-match xG aggregates, last-five matches. Not shot-level PIT xG and not match-level historical observations. Eligible only as a pre-season prior for 2026-27 targets.",
        "raw_payloads_are_private": True,
    }
    (out / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in summary.items() if k != "payload_hashes"}, ensure_ascii=False))
    return summary


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True)
    parser.add_argument("--max-credits", type=int, default=26)
    parser.add_argument("--reserve-credits", type=int, default=50)
    parser.add_argument("--season", type=int, default=2025)
    parser.add_argument("--last", type=int, default=5)
    args = parser.parse_args()
    result = collect(os.environ.get("STRIKERAPI_API_KEY", ""), Path(args.out),
                     args.max_credits, args.reserve_credits, args.season, args.last)
    if not result["snapshot_count"]:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
