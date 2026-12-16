#!/usr/bin/env python3
"""Credit-capped, private StrikerAPI lineup and availability snapshot collector."""
from __future__ import annotations

import argparse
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
COSTS = {"get_data_status": 1, "get_schedule": 2, "get_availability": 10, "get_lineups": 5}


def utc_now():
    return datetime.now(timezone.utc)


def parse_utc(value):
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            return None
        return parsed.astimezone(timezone.utc)
    except ValueError:
        return None


def remaining_credits(headers):
    for key, value in (headers or {}).items():
        if str(key).lower() in ("x-credits-remaining", "credits-remaining", "x-credit-balance"):
            try:
                return int(value)
            except (TypeError, ValueError):
                return None
    return None


def canonical_payload(payload):
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return raw.decode("utf-8"), hashlib.sha256(raw).hexdigest(), len(raw)


def games_from_schedule(payload, league, now, horizon_hours=168):
    data = payload.get("data", payload) if isinstance(payload, dict) else {}
    games = data.get("games") if isinstance(data, dict) else None
    if not isinstance(games, list):
        raise ValueError(f"{league}: schedule response missing games[]")
    selected = []
    end = now + timedelta(hours=horizon_hours)
    seen = set()
    for game in games:
        if not isinstance(game, dict):
            continue
        game_id = str(game.get("game_id") or "").strip()
        kickoff = parse_utc(game.get("starts_at"))
        if not game_id or kickoff is None or kickoff <= now or kickoff > end:
            continue
        if game_id in seen:
            raise ValueError(f"{league}: duplicate scheduled game_id {game_id}")
        seen.add(game_id)
        selected.append({
            "game_id": game_id, "league": league, "league_slug": LEAGUES[league],
            "kickoff_utc": kickoff.isoformat().replace("+00:00", "Z"),
            "home": (game.get("home") or {}).get("name"),
            "away": (game.get("away") or {}).get("name"),
        })
    return sorted(selected, key=lambda x: (x["kickoff_utc"], x["game_id"]))


def collect(api_key, out: Path, max_credits=100, reserve_credits=300,
            max_lineups=8, lineup_window_minutes=120, now=None, caller=post):
    if not api_key:
        raise ValueError("STRIKERAPI_API_KEY is required")
    if max_credits < 1 or reserve_credits < 0 or max_lineups < 0:
        raise ValueError("invalid credit or lineup limits")
    now = now or utc_now()
    out.mkdir(parents=True, exist_ok=True)
    snapshots, errors, schedules = [], [], {}
    spent = 0
    remaining = None
    stop_reason = None

    def call(endpoint, league, identity, params, kickoff=None):
        nonlocal spent, remaining, stop_reason
        cost = COSTS[endpoint]
        if spent + cost > max_credits:
            stop_reason = "PER_RUN_CREDIT_CAP"
            return None
        if remaining is not None and remaining - cost < reserve_credits:
            stop_reason = "PIT_XG_RESERVE_PROTECTED"
            return None
        retrieved = now.isoformat().replace("+00:00", "Z")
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
            "kickoff_utc": kickoff, "retrieved_at_utc": retrieved,
            "request_params": params, "http_status": status,
            "credits_charged": cost, "canonical_payload": canonical,
            "payload_sha256": digest, "payload_bytes": size,
        })
        spent += cost
        observed_remaining = remaining_credits(headers)
        remaining = observed_remaining
        if remaining is None:
            stop_reason = "CREDIT_HEADER_MISSING_STOPPED"
        return payload

    status_payload = call("get_data_status", None, "all_datasets", {})
    if status_payload is None or remaining is None:
        stop_reason = stop_reason or "DATA_STATUS_UNAVAILABLE"
    else:
        # The status request itself costs one credit. The cap is applied against
        # the provider's actual remaining balance, preserving the PIT reserve.
        initial_balance = remaining + COSTS["get_data_status"]
        allowed_total = min(max_credits, max(0, initial_balance - reserve_credits))
        if allowed_total < spent:
            stop_reason = "PIT_XG_RESERVE_PROTECTED"
        else:
            for league, slug in LEAGUES.items():
                if spent + COSTS["get_schedule"] > allowed_total:
                    stop_reason = "PER_RUN_CREDIT_CAP"
                    break
                if remaining is None or remaining - COSTS["get_schedule"] < reserve_credits:
                    stop_reason = "PIT_XG_RESERVE_PROTECTED"
                    break
                payload = call("get_schedule", league, slug, {"days": 7, "league": slug})
                if payload is None:
                    break
                try:
                    schedules[league] = games_from_schedule(payload, league, now)
                except ValueError as exc:
                    errors.append({"endpoint": "get_schedule", "league": league, "error": str(exc)})
                    stop_reason = "SCHEDULE_SCHEMA_INVALID"
                    break
                if remaining is None:
                    break

            if stop_reason not in ("CREDIT_HEADER_MISSING_STOPPED", "API_CALL_FAILED",
                                   "API_NON_200", "SCHEDULE_SCHEMA_INVALID", "PIT_XG_RESERVE_PROTECTED",
                                   "PER_RUN_CREDIT_CAP"):
                stop_reason = None

            if stop_reason is None:
                for league, slug in LEAGUES.items():
                    if not schedules.get(league):
                        continue
                    if spent + COSTS["get_availability"] > allowed_total:
                        stop_reason = "PER_RUN_CREDIT_CAP"
                        break
                    if remaining is None or remaining - COSTS["get_availability"] < reserve_credits:
                        stop_reason = "PIT_XG_RESERVE_PROTECTED"
                        break
                    payload = call("get_availability", league, slug,
                                   {"league": slug, "absent_only": False})
                    if payload is None:
                        break
                    if remaining is None:
                        break

            if stop_reason is None:
                candidates = []
                for league_rows in schedules.values():
                    for game in league_rows:
                        kickoff = parse_utc(game["kickoff_utc"])
                        if kickoff and now < kickoff <= now + timedelta(minutes=lineup_window_minutes):
                            candidates.append(game)
                candidates.sort(key=lambda x: (x["kickoff_utc"], x["league"], x["game_id"]))
                for game in candidates[:max_lineups]:
                    if spent + COSTS["get_lineups"] > allowed_total:
                        stop_reason = "PER_RUN_CREDIT_CAP"
                        break
                    if remaining is None or remaining - COSTS["get_lineups"] < reserve_credits:
                        stop_reason = "PIT_XG_RESERVE_PROTECTED"
                        break
                    call("get_lineups", game["league"], game["game_id"],
                         {"game_id": game["game_id"], "league": game["league_slug"]},
                         kickoff=game["kickoff_utc"])
                    if remaining is None:
                        break

    ingest = {"schema": "strikerapi-private-snapshots-v1", "snapshots": snapshots}
    (out / "ingest_payload.json").write_text(json.dumps(ingest, ensure_ascii=False), encoding="utf-8")
    summary = {
        "schema": "strikerapi-lineup-availability-probe-v1",
        "created_at_utc": now.isoformat().replace("+00:00", "Z"),
        "max_credits": max_credits, "reserve_credits": reserve_credits,
        "estimated_credits_used": spent, "provider_credits_remaining": remaining,
        "stop_reason": stop_reason, "snapshot_count": len(snapshots),
        "endpoint_counts": {endpoint: sum(x["endpoint"] == endpoint for x in snapshots)
                            for endpoint in COSTS},
        "league_schedule_counts": {league: len(rows) for league, rows in schedules.items()},
        "lineup_candidates_in_window": sum(
            1 for rows in schedules.values() for game in rows
            if (parse_utc(game["kickoff_utc"]) is not None and
                now < parse_utc(game["kickoff_utc"]) <= now + timedelta(minutes=lineup_window_minutes))
        ),
        "errors": errors,
        "payload_hashes": [{"endpoint": x["endpoint"], "league": x["league"],
                            "identity": x["identity"], "sha256": x["payload_sha256"],
                            "bytes": x["payload_bytes"]} for x in snapshots],
        "raw_payloads_are_private": True,
        "availability_semantics": "Recent matchday-squad absence only; not an injury report.",
        "lineup_semantics": "Provider lineup response is kept raw; confirmed/predicted semantics must be parsed and preserved separately.",
    }
    (out / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in summary.items() if k != "payload_hashes"}, ensure_ascii=False))
    return summary


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True)
    parser.add_argument("--max-credits", type=int, default=100)
    parser.add_argument("--reserve-credits", type=int, default=300)
    parser.add_argument("--max-lineups", type=int, default=8)
    parser.add_argument("--lineup-window-minutes", type=int, default=120)
    args = parser.parse_args()
    result = collect(os.environ.get("STRIKERAPI_API_KEY", ""), Path(args.out),
                     args.max_credits, args.reserve_credits,
                     args.max_lineups, args.lineup_window_minutes)
    if not result["snapshot_count"]:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
