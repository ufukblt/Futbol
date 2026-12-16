#!/usr/bin/env python3
"""Collect rights-cleared StrikerAPI current-season results and upcoming fixtures.

One private list_games snapshot per league/status is retained in Supabase.
The free-plan credit reserve is hard enforced. This script does not use
Open-Matchday, ESPN, PitchAPI or any xG provider.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

from strikerapi_collector import post

LEAGUES = {
    "Premier League": "soccer",
    "La Liga": "laliga",
    "Bundesliga": "bundesliga",
    "Serie A": "seriea",
    "Ligue 1": "ligue1",
}
COSTS = {"get_data_status": 1, "list_games": 2}


def unwrap(payload):
    if isinstance(payload, dict) and isinstance(payload.get("data"), dict):
        return payload["data"]
    return payload if isinstance(payload, dict) else {}


def parse_utc(value):
    if not isinstance(value, str):
        return None
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return dt.astimezone(timezone.utc) if dt.tzinfo else None
    except ValueError:
        return None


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


def normalize_games(payload, league, expected_status, now, future_days=60):
    games = unwrap(payload).get("games")
    if not isinstance(games, list):
        raise ValueError("list_games response missing data.games array")
    results, fixtures = [], []
    seen = set()
    future_limit = now + timedelta(days=future_days)
    for game in games:
        if not isinstance(game, dict):
            continue
        status = str(game.get("status") or "").lower()
        if status != expected_status:
            continue
        game_id = str(game.get("game_id") or "").strip()
        kickoff = parse_utc(game.get("starts_at"))
        home, away = game.get("home") or {}, game.get("away") or {}
        home_name, away_name = str(home.get("name") or "").strip(), str(away.get("name") or "").strip()
        if not game_id or game_id in seen or kickoff is None or not home_name or not away_name:
            continue
        seen.add(game_id)
        base = {
            "game_id": game_id,
            "league": league,
            "kickoff_utc": kickoff.isoformat(),
            "home": home_name,
            "away": away_name,
            "home_team_id": str(home.get("team_id") or ""),
            "away_team_id": str(away.get("team_id") or ""),
            "status": status,
        }
        if expected_status == "final":
            hg, ag = home.get("score"), away.get("score")
            if (isinstance(hg, bool) or not isinstance(hg, int) or hg < 0 or
                    isinstance(ag, bool) or not isinstance(ag, int) or ag < 0):
                continue
            results.append({**base, "home_goals": hg, "away_goals": ag})
        elif expected_status == "scheduled":
            if now < kickoff <= future_limit:
                fixtures.append(base)
    key = "results" if expected_status == "final" else "fixtures"
    rows = results if key == "results" else fixtures
    rows.sort(key=lambda x: (x["kickoff_utc"], x["game_id"]))
    return rows


def write_csv(path, rows, fields):
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows({k: row.get(k) for k in fields} for row in rows)


def collect(api_key, out: Path, max_credits=200, reserve_credits=300,
            season=2026, limit=200, future_days=60, caller=post, now=None):
    if not api_key:
        raise ValueError("STRIKERAPI_API_KEY is required")
    if max_credits < 1 or reserve_credits < 0 or limit < 1 or future_days < 1:
        raise ValueError("Invalid credit, limit or date-window settings")
    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None:
        raise ValueError("now must be timezone-aware")
    now = now.astimezone(timezone.utc)
    out.mkdir(parents=True, exist_ok=True)
    snapshots, results, fixtures, errors = [], [], [], []
    spent, remaining, stop_reason = 0, None, None
    budget_limit = max_credits

    def call(endpoint, league, identity, params):
        nonlocal spent, remaining, stop_reason
        cost = COSTS[endpoint]
        if spent + cost > budget_limit:
            stop_reason = "PER_RUN_CREDIT_CAP"
            return None
        if remaining is not None and remaining - cost < reserve_credits:
            stop_reason = "PIT_CREDIT_RESERVE_PROTECTED"
            return None
        retrieved_dt = datetime.now(timezone.utc)
        retrieved_ms = int(retrieved_dt.timestamp() * 1000)
        retrieved = datetime.fromtimestamp(retrieved_ms / 1000, timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")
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
            "kickoff_utc": None, "retrieved_at_utc": retrieved,
            "request_params": params, "http_status": status,
            "credits_charged": cost, "canonical_payload": canonical,
            "payload_sha256": digest, "payload_bytes": size, "snapshot_time_ms": retrieved_ms,
        })
        spent += cost
        remaining = remaining_credits(headers)
        if remaining is None:
            stop_reason = "CREDIT_HEADER_MISSING_STOPPED"
        return {
            "payload": payload, "identity": identity, "retrieved_at_utc": retrieved,
            "payload_sha256": digest, "payload_bytes": size, "snapshot_time_ms": retrieved_ms,
        }

    status_record = call("get_data_status", None, "all_datasets", {})
    if status_record is None or remaining is None:
        stop_reason = stop_reason or "DATA_STATUS_UNAVAILABLE"
    else:
        initial_balance = remaining + COSTS["get_data_status"]
        budget_limit = min(max_credits, max(0, initial_balance - reserve_credits))
        if budget_limit < spent + COSTS["list_games"]:
            stop_reason = "PIT_CREDIT_RESERVE_PROTECTED"
        else:
            for league, slug in LEAGUES.items():
                for status in ("final", "scheduled"):
                    identity = f"{season}_{slug}_{status}"
                    params = {"league": slug, "season": season, "stage": "league",
                              "status": status, "limit": limit}
                    record = call("list_games", league, identity, params)
                    if record is None:
                        break
                    try:
                        rows = normalize_games(record["payload"], league, status, now, future_days)
                    except ValueError as exc:
                        errors.append({"endpoint": "list_games", "league": league,
                                       "identity": identity, "error": str(exc)})
                        stop_reason = "LIST_GAMES_SCHEMA_INVALID"
                        break
                    for row in rows:
                        row["source_snapshot_id"] = (
                            f"strikerapi_list_games:{identity}:"
                            f"{record['snapshot_time_ms']}:{record['payload_sha256']}"
                        )
                    if status == "final":
                        results.extend(rows)
                    else:
                        fixtures.extend(rows)
                    record["row_count"] = len(rows)
                    record["status_filter"] = status
                    record["league"] = league
                    record["request_params"] = params
                    # The exact snapshot ID and payload hash are stored with every row.
                    if stop_reason in ("API_CALL_FAILED", "API_NON_200",
                                       "CREDIT_HEADER_MISSING_STOPPED",
                                       "PIT_CREDIT_RESERVE_PROTECTED", "PER_RUN_CREDIT_CAP"):
                        break
                if stop_reason in ("API_CALL_FAILED", "API_NON_200",
                                   "CREDIT_HEADER_MISSING_STOPPED",
                                   "PIT_CREDIT_RESERVE_PROTECTED", "PER_RUN_CREDIT_CAP",
                                   "LIST_GAMES_SCHEMA_INVALID"):
                    break

    ingest = {"schema": "strikerapi-private-snapshots-v1", "snapshots": snapshots}
    (out / "ingest_payload.json").write_text(json.dumps(ingest, ensure_ascii=False), encoding="utf-8")
    result_fields = ["game_id", "league", "kickoff_utc", "home", "away",
                     "home_team_id", "away_team_id", "home_goals", "away_goals",
                     "status", "source_snapshot_id"]
    fixture_fields = ["game_id", "league", "kickoff_utc", "home", "away",
                      "home_team_id", "away_team_id", "status", "source_snapshot_id"]
    write_csv(out / "results.csv", results, result_fields)
    write_csv(out / "fixtures.csv", fixtures, fixture_fields)
    summary = {
        "schema": "strikerapi-rights-cleared-results-fixtures-v1",
        "season": season,
        "max_credits": max_credits,
        "reserve_credits": reserve_credits,
        "estimated_credits_used": spent,
        "provider_credits_remaining": remaining,
        "stop_reason": stop_reason,
        "snapshot_count": len(snapshots),
        "results_count": len(results),
        "fixtures_count": len(fixtures),
        "results_by_league": {league: sum(1 for r in results if r["league"] == league) for league in LEAGUES},
        "fixtures_by_league": {league: sum(1 for r in fixtures if r["league"] == league) for league in LEAGUES},
        "source_snapshots": [
            {"endpoint": s["endpoint"], "league": s["league"], "identity": s["identity"],
             "retrieved_at_utc": s["retrieved_at_utc"], "payload_sha256": s["payload_sha256"],
             "payload_bytes": s["payload_bytes"]}
            for s in snapshots
        ],
        "errors": errors,
        "rights": "StrikerAPI own-model training and derived commercial outputs permitted by provider terms while account remains open; raw payloads remain private and are not redistributed.",
        "raw_payloads_private": True,
        "uses_open_matchday": False,
        "uses_espn": False,
        "uses_pitchapi": False,
        "uses_xg_provider": False,
    }
    (out / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False))
    return summary


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True)
    parser.add_argument("--max-credits", type=int, default=200)
    parser.add_argument("--reserve-credits", type=int, default=300)
    parser.add_argument("--season", type=int, default=2026)
    parser.add_argument("--limit", type=int, default=200)
    parser.add_argument("--future-days", type=int, default=60)
    args = parser.parse_args()
    result = collect(
        os.environ.get("STRIKERAPI_API_KEY", ""), Path(args.out),
        max_credits=args.max_credits, reserve_credits=args.reserve_credits,
        season=args.season, limit=args.limit, future_days=args.future_days,
    )
    if result["snapshot_count"] == 0 and result["stop_reason"] != "PIT_CREDIT_RESERVE_PROTECTED":
        raise SystemExit(2)


if __name__ == "__main__":
    main()
