#!/usr/bin/env python3
"""Build an exact, team-targeted league-stage StrikerAPI game list.

Input target fixtures CSV: date,league,home_team,away_team.
Queries each distinct target club (2 credits per club), then selects only
strictly earlier completed league matches at that club's requested venue.
No fuzzy team aliases or guessed provider IDs are accepted.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import re
import unicodedata
from collections import defaultdict
from datetime import date, datetime, timezone
from pathlib import Path

from strikerapi_collector import post, provider_league_slug, utc_now

COST_PER_TEAM = 2
LEAGUES = ("Premier League", "La Liga", "Bundesliga", "Serie A", "Ligue 1")


def norm(value):
    value = unicodedata.normalize("NFKD", str(value or ""))
    value = "".join(char for char in value if not unicodedata.combining(char))
    return re.sub(r"[^a-z0-9]+", " ", value.casefold()).strip()


def read_targets(path):
    with open(path, encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        rows = list(reader)
        fields = set(reader.fieldnames or [])
    required = {"date", "league", "home_team", "away_team"}
    if not rows or not required.issubset(fields):
        raise ValueError(f"target CSV requires {sorted(required)}")
    for row in rows:
        if row["league"] not in LEAGUES:
            raise ValueError(f"unsupported league {row['league']}")
        date.fromisoformat(row["date"][:10])
        if not row["home_team"].strip() or not row["away_team"].strip():
            raise ValueError("blank target team")
    return rows


def _credits_remaining(headers):
    for key, value in (headers or {}).items():
        if str(key).casefold() == "x-credits-remaining":
            try:
                return int(value)
            except (TypeError, ValueError):
                return None
    return None


def _game_time(game):
    try:
        stamp = datetime.fromisoformat(str(game.get("starts_at", "")).replace("Z", "+00:00"))
        if stamp.tzinfo is None:
            return None
        return stamp.astimezone(timezone.utc)
    except (TypeError, ValueError):
        return None


def build(targets, out, key, last=4, max_credits=100, from_date=None, to_date=None):
    if not 1 <= last <= 5:
        raise ValueError("last must be 1..5")
    if max_credits < COST_PER_TEAM:
        raise ValueError("max_credits must be at least 2")
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)

    # Query once per unique (league, exact club name), not once per league.
    # A team-filtered response returns the club's full season schedule and avoids
    # truncating the league-wide schedule to its newest 200 matches.
    teams = {}
    for row in targets:
        for venue, field in (("home", "home_team"), ("away", "away_team")):
            name = row[field].strip()
            teams[(row["league"], norm(name))] = name

    schedules = {}
    queries = []
    errors = []
    credits_used = 0
    provider_credits_remaining = None
    for (league, normalized), team_name in sorted(teams.items()):
        if provider_credits_remaining is not None and provider_credits_remaining < COST_PER_TEAM:
            errors.append({"league": league, "team": team_name, "error": "PROVIDER_CREDITS_LOW"})
            break
        if credits_used + COST_PER_TEAM > max_credits:
            errors.append({
                "league": league, "team": team_name,
                "error": "CREDIT_BUDGET_EXHAUSTED",
            })
            continue
        params = {
            "league": provider_league_slug(league),
            "team": team_name,
            "stage": "league",
            "status": "final",
            "limit": 100,
        }
        if from_date:
            params["from"] = from_date
        if to_date:
            params["to"] = to_date
        try:
            payload, status, headers = post("list_games", params, key)
            # A successful HTTP response consumes credits even if its JSON schema is invalid.
            credits_used += COST_PER_TEAM
            provider_credits_remaining = _credits_remaining(headers)
            data = payload.get("data", payload) if isinstance(payload, dict) else {}
            games = data.get("games") if isinstance(data, dict) else None
            if not isinstance(games, list):
                raise ValueError("Expected data.games list")
            raw = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
            digest = hashlib.sha256(raw).hexdigest()
            schedules[(league, normalized)] = games
            queries.append({
                "league": league, "team": team_name, "params": params,
                "http_status": status, "games_returned": len(games),
                "sha256": digest,
            })
        except (RuntimeError, ValueError) as exc:
            errors.append({"league": league, "team": team_name, "error": str(exc)})

    selected = {}
    for target in targets:
        target_day = date.fromisoformat(target["date"][:10])
        for venue, field in (("home", "home_team"), ("away", "away_team")):
            team_name = target[field].strip()
            key_tuple = (target["league"], norm(team_name))
            games = schedules.get(key_tuple)
            if games is None:
                errors.append({
                    "league": target["league"],
                    "target": f'{target["home_team"]} vs {target["away_team"]}',
                    "team": team_name,
                    "error": "TEAM_SCHEDULE_UNAVAILABLE",
                })
                continue

            venue_matches = []
            for game in games:
                if game.get("status") != "final":
                    continue
                venue_team = game.get(venue) or {}
                if norm(venue_team.get("name")) != norm(team_name):
                    continue
                stamp = _game_time(game)
                # Conservative chronology: exclude the entire target UTC date.
                if stamp is None or stamp.date() >= target_day:
                    continue
                venue_matches.append((stamp, game))

            venue_matches.sort(key=lambda item: item[0], reverse=True)
            chosen = venue_matches[:last]
            if len(chosen) < 3:
                errors.append({
                    "league": target["league"],
                    "target": f'{target["home_team"]} vs {target["away_team"]}',
                    "team": team_name,
                    "venue": venue,
                    "error": "INSUFFICIENT_EXACT_VENUE_HISTORY",
                    "available_games": len(chosen),
                })

            for stamp, game in chosen:
                game_id = str(game.get("game_id") or "").strip()
                home = game.get("home") or {}
                away = game.get("away") or {}
                if not game_id or not all((
                    home.get("team_id"), away.get("team_id"),
                    home.get("name"), away.get("name"),
                )):
                    errors.append({
                        "league": target["league"],
                        "team": team_name,
                        "game_id": game_id or None,
                        "error": "MISSING_GAME_OR_TEAM_IDENTITY",
                    })
                    continue
                existing = selected.get(game_id)
                candidate = {
                    "game_id": game_id,
                    "league": target["league"],
                    "stage": "league",
                    "kickoff_utc": stamp.isoformat().replace("+00:00", "Z"),
                    "home_team": home["name"],
                    "away_team": away["name"],
                    "home_team_id": str(home["team_id"]),
                    "away_team_id": str(away["team_id"]),
                }
                if existing and existing != candidate:
                    errors.append({
                        "game_id": game_id,
                        "error": "CONFLICTING_GAME_IDENTITY",
                    })
                    selected.pop(game_id, None)
                elif game_id not in selected:
                    selected[game_id] = candidate

    fields = [
        "game_id", "league", "stage", "kickoff_utc",
        "home_team", "away_team", "home_team_id", "away_team_id",
    ]
    with (out / "pit_games.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        for row in sorted(selected.values(), key=lambda item: (
            item["league"], item["kickoff_utc"], item["game_id"]
        )):
            writer.writerow(row)

    result = {
        "schema": "strikerapi-pit-game-crosswalk-v2",
        "created_at_utc": utc_now(),
        "target_fixtures": len(targets),
        "unique_target_teams": len(teams),
        "team_schedule_queries": len(queries),
        "estimated_credits_used": credits_used,
        "provider_credits_remaining": provider_credits_remaining,
        "budget_credits": max_credits,
        "unique_pit_games": len(selected),
        "last_venue_matches_requested": last,
        "queries": queries,
        "errors": errors,
        "output": "pit_games.csv",
        "policy": (
            "One exact team-filtered list_games query per unique league/team; "
            "stage=league and status=final; exact normalized venue-side team match; "
            "strictly earlier UTC calendar dates; no fuzzy aliases; duplicate game IDs deduplicated."
        ),
    }
    (out / "summary.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--targets", required=True)
    parser.add_argument("--out", default="strikerapi_pit_crosswalk")
    parser.add_argument("--last", type=int, default=4)
    parser.add_argument("--max-credits", type=int, default=100)
    parser.add_argument("--from-date")
    parser.add_argument("--to-date")
    args = parser.parse_args()
    api_key = os.environ.get("STRIKERAPI_API_KEY")
    if not api_key:
        parser.error("STRIKERAPI_API_KEY is required")
    print(json.dumps(
        build(
            read_targets(args.targets), args.out, api_key,
            args.last, args.max_credits, args.from_date, args.to_date,
        ),
        ensure_ascii=False, indent=2,
    ))


if __name__ == "__main__":
    main()
