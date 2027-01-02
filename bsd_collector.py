#!/usr/bin/env python3
"""BSD free football API probe. Raw provider payloads stay in the runner temp directory."""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
import os
import re
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

BASE = "https://sports.bzzoiro.com/api/v2"
TARGETS = {
    "England": ("Premier League", {"premier league"}),
    "Spain": ("La Liga", {"la liga", "laliga", "primera division"}),
    "Germany": ("Bundesliga", {"bundesliga"}),
    "Italy": ("Serie A", {"serie a", "serie a tim"}),
    "France": ("Ligue 1", {"ligue 1", "ligue 1 uber eats"}),
}
ENDPOINTS = ("detail", "stats", "lineups", "odds")
# Resolve current league IDs from the provider's country-scoped league index.
# Do not pin IDs: BSD's IDs are provider-specific and the previous pinned
# crosswalk was stale for at least one league.


class BSDError(RuntimeError):
    pass


def utc_now():
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def norm(value):
    return re.sub(r"[^a-z0-9]+", " ", str(value or "").casefold()).strip()


def request_json(path, api_key, timeout=30):
    req = Request(BASE + path, headers={
        "Authorization": f"Token {api_key}",
        "Accept": "application/json",
        "User-Agent": "FutbolModelBSDProbe/1.0",
    })
    try:
        with urlopen(req, timeout=timeout) as response:
            raw = response.read()
            try:
                payload = json.loads(raw.decode("utf-8"))
            except json.JSONDecodeError as exc:
                raise BSDError(f"INVALID_JSON path={path}") from exc
            return payload, response.status, dict(response.headers), raw
    except HTTPError as exc:
        body = exc.read().decode("utf-8", "replace")
        if exc.code == 429:
            raise BSDError(f"RATE_LIMIT status=429 retry_after={exc.headers.get('Retry-After')}") from exc
        if exc.code in (401, 403, 402):
            raise BSDError(f"AUTH_OR_ENTITLEMENT status={exc.code} path={path} body={body[:300]}") from exc
        raise BSDError(f"HTTP_{exc.code} path={path} body={body[:300]}") from exc
    except (URLError, TimeoutError) as exc:
        raise BSDError(f"NETWORK_ERROR path={path}: {exc}") from exc


def items(payload):
    """Extract a list from common paginated BSD response envelopes."""
    if isinstance(payload, list):
        return payload
    if not isinstance(payload, dict):
        return []
    for key in ("results", "events", "leagues", "items", "players", "squad"):
        value = payload.get(key)
        if isinstance(value, list):
            return value
    data = payload.get("data")
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        for key in ("results", "events", "leagues", "items", "players", "squad"):
            value = data.get(key)
            if isinstance(value, list):
                return value
    return []


def object_data(payload):
    if not isinstance(payload, dict):
        return {}
    data = payload.get("data")
    return data if isinstance(data, dict) else payload


def get_season_id(obj, _depth=0):
    """Resolve a season ID from documented BSD response wrappers, failing closed."""
    if _depth > 4:
        return None
    if isinstance(obj, list):
        current = [row for row in obj if isinstance(row, dict) and row.get("is_current") is True]
        candidates = current if current else (obj if len(obj) == 1 else [])
        return get_season_id(candidates[0], _depth + 1) if len(candidates) == 1 else None
    if not isinstance(obj, dict):
        return None
    for key in ("season_id", "current_season_id", "id"):
        value = obj.get(key)
        if value is not None and str(value).strip():
            return str(value).strip()
    for key in ("current_season", "season", "currentSeason", "data", "result"):
        nested = obj.get(key)
        if isinstance(nested, (dict, list)):
            found = get_season_id(nested, _depth + 1)
            if found:
                return found
        elif key in ("current_season", "season") and nested is not None and str(nested).strip():
            return str(nested).strip()
    for key in ("seasons", "results"):
        rows = obj.get(key)
        if isinstance(rows, list):
            found = get_season_id(rows, _depth + 1)
            if found:
                return found
    return None


def describe_season_payload(payload):
    """Return safe structural diagnostics, never the raw season response."""
    if isinstance(payload, dict):
        result = {"type": "object", "keys": sorted(str(k) for k in payload)}
        for key in ("id", "season_id", "current_season_id", "name", "year", "is_current"):
            value = payload.get(key)
            if isinstance(value, (str, int, float, bool)) or value is None:
                if key in payload:
                    result[key] = value
        for key in ("data", "current_season", "season", "result"):
            nested = payload.get(key)
            if isinstance(nested, dict):
                result[key + "_keys"] = sorted(str(k) for k in nested)
            elif isinstance(nested, list):
                result[key + "_count"] = len(nested)
        for key in ("seasons", "results"):
            nested = payload.get(key)
            if isinstance(nested, list):
                result[key + "_count"] = len(nested)
                result[key + "_first_keys"] = sorted(str(k) for k in nested[0]) if nested and isinstance(nested[0], dict) else []
        return result
    if isinstance(payload, list):
        return {"type": "array", "count": len(payload),
                "first_keys": sorted(str(k) for k in payload[0]) if payload and isinstance(payload[0], dict) else []}
    return {"type": type(payload).__name__}

def get_id(obj):
    if not isinstance(obj, dict):
        return None
    for key in ("id", "event_id", "league_id"):
        if obj.get(key) is not None:
            return str(obj[key])
    return None

def get_team_id(event, detail, side):
    """Resolve a team ID from event/detail shapes without name-based guessing."""
    for obj in (detail, event):
        if not isinstance(obj, dict):
            continue
        for key in (f"{side}_team_id", f"{side}_id"):
            value = obj.get(key)
            if value is not None and str(value).strip():
                return str(value).strip()
        nested = obj.get(f"{side}_team")
        if isinstance(nested, dict) and nested.get("id") is not None:
            return str(nested["id"])
        nested = obj.get(side)
        if isinstance(nested, dict) and nested.get("id") is not None:
            return str(nested["id"])
        teams = obj.get("teams")
        if isinstance(teams, dict):
            nested = teams.get(side)
            if isinstance(nested, dict) and nested.get("id") is not None:
                return str(nested["id"])
    return None


def summarize_squad_availability(payload):
    """Count current availability statuses; never treat missing as available."""
    counts = Counter()
    players = items(payload)
    for player in players:
        status = str(player.get("availability") or "unknown").strip().casefold()
        if status not in {"available", "injured", "doubtful", "suspended"}:
            status = "unknown"
        counts[status] += 1
        if player.get("injury_type"):
            counts["injury_type_present"] += 1
        if player.get("injury_expected_return"):
            counts["expected_return_present"] += 1
    return {
        "players": len(players),
        "available": counts["available"],
        "injured": counts["injured"],
        "doubtful": counts["doubtful"],
        "suspended": counts["suspended"],
        "unknown": counts["unknown"],
        "injury_type_present": counts["injury_type_present"],
        "expected_return_present": counts["expected_return_present"],
    }

def numeric_xg(value):
    if value is None or isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if number >= 0 else None


def match_level_xg_details(stats_obj):
    """Extract match-level xG and its measured/estimated provenance."""
    bag = stats_obj.get("stats")
    if not isinstance(bag, dict):
        return {"total": None, "home": None, "away": None, "measured": False, "estimated_sides": 0, "unknown_flags": 0}
    values, side_values, estimated_sides, unknown_flags = [], {}, 0, 0
    for side in ("home", "away"):
        side_obj = bag.get(side)
        if not isinstance(side_obj, dict):
            return {"total": None, "home": None, "away": None, "measured": False, "estimated_sides": estimated_sides, "unknown_flags": unknown_flags}
        raw = side_obj.get("xg")
        flag = None
        if isinstance(raw, dict):
            value = numeric_xg(raw.get("actual"))
            flag = raw.get("estimated") if isinstance(raw.get("estimated"), bool) else None
        else:
            value = numeric_xg(raw)
            flag = side_obj.get("xg_estimated") if isinstance(side_obj.get("xg_estimated"), bool) else None
        if value is None:
            return {"total": None, "home": None, "away": None, "measured": False, "estimated_sides": estimated_sides, "unknown_flags": unknown_flags}
        values.append(value)
        side_values[side] = value
        if flag is True:
            estimated_sides += 1
        elif flag is None:
            unknown_flags += 1
    return {
        "total": sum(values),
        "home": side_values.get("home"),
        "away": side_values.get("away"),
        "measured": estimated_sides == 0 and unknown_flags == 0,
        "estimated_sides": estimated_sides,
        "unknown_flags": unknown_flags,
    }


def match_level_xg(stats_obj):
    """Compatibility helper returning a numeric total only when present."""
    return match_level_xg_details(stats_obj)["total"]


def shotmap_xg_details(shotmap):
    """Separate measured, estimated, unknown-flag and shootout xG values."""
    result = {
        "total": None, "count": 0, "measured_total": 0.0,
        "measured_count": 0, "estimated_count": 0,
        "unknown_flag_count": 0, "shootout_count": 0,
        "home_total": 0.0, "away_total": 0.0, "unknown_side_count": 0,
        "duplicate_shot_rows": 0, "duplicate_shot_keys": 0,
        "duplicate_shot_xg_sum": 0.0,
    }
    if not isinstance(shotmap, list) or not shotmap:
        return result
    total = 0.0
    seen_shot_keys = set()
    duplicate_keys = set()
    for shot in shotmap:
        if not isinstance(shot, dict):
            continue
        if str(shot.get("sit") or "").casefold() == "shootout":
            result["shootout_count"] += 1
            continue
        value = None
        for key in ("xg", "expected_goals", "expectedGoals", "shot_xg", "xG"):
            value = numeric_xg(shot.get(key))
            if value is not None:
                break
        if value is None:
            continue
        total += value
        result["count"] += 1
        shot_key = (shot.get("home"), shot.get("min"), shot.get("player_id"))
        if all(part is not None for part in shot_key):
            if shot_key in seen_shot_keys:
                result["duplicate_shot_rows"] += 1
                duplicate_keys.add(shot_key)
                result["duplicate_shot_xg_sum"] += value
            else:
                seen_shot_keys.add(shot_key)
        if shot.get("home") is True:
            result["home_total"] += value
        elif shot.get("home") is False:
            result["away_total"] += value
        else:
            result["unknown_side_count"] += 1
        flag = shot.get("xg_estimated")
        if flag is False:
            result["measured_total"] += value
            result["measured_count"] += 1
        elif flag is True:
            result["estimated_count"] += 1
        else:
            result["unknown_flag_count"] += 1
    result["total"] = total if result["count"] else None
    result["duplicate_shot_keys"] = len(duplicate_keys)
    return result


def xg_per_minute_totals(stats_obj):
    """Sum the per-minute xG series only when both sides are fully numeric."""
    rows = stats_obj.get("xg_per_minute")
    if not isinstance(rows, list) or not rows:
        return {"home": None, "away": None, "total": None, "buckets": 0}
    home_values, away_values = [], []
    for row in rows:
        if not isinstance(row, dict):
            return {"home": None, "away": None, "total": None, "buckets": len(rows)}
        home = numeric_xg(row.get("xg_home"))
        away = numeric_xg(row.get("xg_away"))
        if home is None or away is None:
            return {"home": None, "away": None, "total": None, "buckets": len(rows)}
        home_values.append(home)
        away_values.append(away)
    home_total, away_total = sum(home_values), sum(away_values)
    return {"home": home_total, "away": away_total, "total": home_total + away_total, "buckets": len(rows)}


def shotmap_xg(shotmap):
    """Compatibility helper returning total and non-shootout priced-shot count."""
    details = shotmap_xg_details(shotmap)
    return details["total"], details["count"]


def persist(root, key, payload, retrieved_at, status, headers, raw_response_bytes,
            hash_scope="exact_http_response_body_bytes"):
    # Production requests pass the exact response body. Test doubles that use
    # the legacy three-item tuple are explicitly labelled as reconstructed JSON.
    raw = raw_response_bytes
    digest = hashlib.sha256(raw).hexdigest()
    safe = re.sub(r"[^A-Za-z0-9_.-]+", "_", key)
    path = root / "raw" / f"{safe}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(raw)
    return {
        "source_key": key, "path": str(path), "retrieved_at_utc": retrieved_at,
        "http_status": status, "sha256": digest, "bytes": len(raw),
        "hash_scope": hash_scope,
        "rate_limit_headers": {k: v for k, v in headers.items()
                               if "rate" in k.casefold() or "limit" in k.casefold()},
    }


def choose_league(payload, canonical, aliases):
    candidates = []
    for row in items(payload):
        name = row.get("name") or row.get("league_name") or row.get("title")
        if norm(name) in {norm(x) for x in aliases}:
            candidates.append(row)
    # Exact canonical-name match preferred; never fuzzy-match a competition.
    exact = [x for x in candidates if norm(x.get("name")) == norm(canonical)]
    pool = exact or candidates
    if len(pool) != 1:
        return None, "NOT_FOUND" if not pool else "AMBIGUOUS"
    return pool[0], "MATCHED"


def collect(start: date, end: date, out: Path, api_key: str, max_events=40, delay=0.1, status="upcoming", max_events_per_league=None):
    if end < start:
        raise ValueError("--to must be on or after --from")
    if max_events < 1 or max_events > 200:
        raise ValueError("--max-events must be between 1 and 200")
    if status not in {"upcoming", "finished", "all"}:
        raise ValueError("--status must be upcoming, finished, or all")
    if max_events_per_league is not None and (max_events_per_league < 1 or max_events_per_league > 50):
        raise ValueError("--max-events-per-league must be between 1 and 50")
    out.mkdir(parents=True, exist_ok=True)
    manifest = {
        "schema": "bsd-private-probe-v1",
        "created_at_utc": utc_now(),
        "window_utc": {"from": start.isoformat(), "to": end.isoformat()},
        "fixture_status_filter": status,
        "max_events_per_league": max_events_per_league,
        "provider": "Bzzoiro Sports Data",
        "raw_data_policy": "Raw BSD responses are temporary runner-local only; never commit or publish them.",
        "leagues": {}, "records": [], "errors": [], "events_seen": 0,
        "event_details": 0, "stats_available": 0, "shotmaps_nonempty": 0,
        "lineups_confirmed_status_available": 0, "lineups_predicted": 0,
        "lineups_missing_or_partial": 0, "odds_consensus_available": 0,
        "unavailable_players_known": 0,
        "shotmap_shots_returned": 0, "shotmap_shots_with_nonnull_xg": 0,
        "shotmap_estimated_xg_matches": 0,
        "matches_with_match_level_xg": 0, "matches_with_shotmap_xg": 0,
        "matches_with_measured_match_xg": 0, "measured_shot_xg_count": 0,
        "estimated_shot_xg_count": 0, "unknown_shot_xg_flag_count": 0,
        "shootout_shots_excluded": 0,
        "xg_reconciliation_matches": 0, "xg_reconciliation_within_0_05": 0,
        "xg_abs_diff_sum": 0.0, "shotmap_xg_sum": 0.0, "match_level_xg_sum": 0.0,
        "matches_with_xg_per_minute": 0, "xg_per_minute_reconciliation_matches": 0,
        "xg_per_minute_within_0_05": 0, "xg_per_minute_abs_diff_sum": 0.0,
        "shotmap_xg_field_counts": {}, "shotmap_first_item_keys": [],
        "xg_audit_rows": [],
        "unavailable_players_nonempty": 0, "http_429": False,
        "team_ids_missing": 0, "teams_with_squad_availability": 0,
        "teams_with_empty_squad": 0,
        "squad_players_returned": 0, "squad_players_available": 0,
        "squad_players_injured": 0, "squad_players_doubtful": 0,
        "squad_players_suspended": 0, "squad_players_unknown": 0,
        "squad_injury_type_present": 0, "squad_expected_return_present": 0,
        "squad_endpoint_errors": 0,
    }
    seen_event_ids = set()
    event_count = 0
    events_seen_by_league = Counter()
    squad_cache = {}

    def fetch(key, path):
        stamp = utc_now()
        response = request_json(path, api_key)
        if not isinstance(response, tuple):
            raise BSDError("INVALID_REQUEST_JSON_RETURN_TYPE")
        if len(response) == 4:
            payload, http_status, headers, raw_response_bytes = response
            hash_scope = "exact_http_response_body_bytes"
        elif len(response) == 3:
            # Backward-compatible test adapter only. This is NOT an exact HTTP
            # body hash and is labelled as reconstructed serialized payload.
            payload, http_status, headers = response
            raw_response_bytes = json.dumps(
                payload, ensure_ascii=False, separators=(",", ":")
            ).encode("utf-8")
            hash_scope = "serialized_payload_fallback_not_wire_bytes"
        else:
            raise BSDError("INVALID_REQUEST_JSON_RETURN_ARITY")
        manifest["records"].append(
            persist(out, key, payload, stamp, http_status, headers,
                    raw_response_bytes, hash_scope)
        )
        time.sleep(max(0, delay))
        return payload

    try:
        for country, (canonical, aliases) in TARGETS.items():
            try:
                # Resolve league ID from BSD's current country-scoped index.
                # Exact canonical/alias matching only; ambiguity or absence fails closed.
                league_payload = fetch(
                    f"league_index_{canonical}",
                    "/leagues/?" + urlencode({"country": country, "limit": 200, "offset": 0}),
                )
                league, league_state = choose_league(league_payload, canonical, aliases)
                if not league:
                    manifest["leagues"][canonical] = {
                        "status": f"LEAGUE_{league_state}",
                        "country_filter": country,
                    }
                    continue
                league_id = get_id(league)
                if not league_id:
                    manifest["leagues"][canonical] = {
                        "status": "MISSING_LEAGUE_ID",
                        "country_filter": country,
                        "provider_league_name": league.get("name"),
                    }
                    continue
                season_payload = fetch(f"season_{canonical}", f"/leagues/{league_id}/season/")
                season_container = object_data(season_payload)
                # BSD wraps the season object under the "season" key.
                season = season_container.get("season") if isinstance(season_container.get("season"), dict) else season_container
                season_id = get_season_id(season_payload) or get_season_id(season)
                season_label = str(season.get("name") or season.get("year") or "")
                season_is_current = season.get("is_current") is True
                season_identity_ok = season_is_current and ("2026/27" in season_label or "2026-2027" in season_label or str(season.get("year") or "") in {"2026", "2026/27", "2026-2027"})
                if not season_id or not season_identity_ok:
                    manifest["leagues"][canonical] = {
                        "status": "SEASON_IDENTITY_UNVERIFIED",
                        "league_id": league_id,
                        "season_id_candidate": season_id,
                        "season_payload_diagnostic": describe_season_payload(season_payload),
                        "season_identity_required": "is_current=true and explicit 2026/27 season label/year",
                    }
                    continue
                event_query = {
                    "league_id": league_id, "season_id": season_id,
                    "date_from": start.isoformat(), "date_to": end.isoformat(),
                    "limit": 200, "offset": 0,
                }
                # The provider's finished-status server filter has returned empty
                # lists for populated historical windows. For finished audits,
                # fetch the bounded date range and apply the documented status
                # values locally rather than treating empty as zero coverage.
                if status == "upcoming":
                    event_query["status"] = "upcoming"
                ep = fetch(f"events_{canonical}", "/events/?" + urlencode(event_query))
                events = items(ep)
                if status == "finished":
                    events = [e for e in events if str(e.get("status") or "").casefold() in {"finished", "ended", "full_time"}]
                if status == "finished":
                    events.sort(
                        key=lambda e: str(
                            e.get("date") or e.get("event_date") or e.get("start_time")
                            or e.get("kickoff") or e.get("scheduled_at") or ""
                        ),
                        reverse=True,
                    )
                manifest["leagues"][canonical] = {
                    "status": "MATCHED",
                    "country_filter": country,
                    "provider_league_name": league.get("name"),
                    "league_id": league_id,
                    "league_id_source": "DYNAMIC_COUNTRY_SCOPED_EXACT_NAME_MATCH",
                    "season_id": season_id,
                    "season_details": {k: season.get(k) for k in ("id", "season_id", "current_season_id", "name", "year", "start_date", "end_date", "is_current") if k in season},
                    "season_identity_verified": True,
                    "events_returned": len(events),
                    "status_filter_mode": "SERVER_UPCOMING" if status == "upcoming" else "CLIENT_SIDE_STATUS",
                }
                league_metrics = manifest["leagues"][canonical]
                league_metrics.update({
                    "events_sampled": 0, "shotmaps_nonempty": 0,
                    "shotmap_shots_returned": 0, "shotmap_shots_with_nonnull_xg": 0,
                    "matches_with_match_level_xg": 0, "matches_with_shotmap_xg": 0,
                    "matches_with_measured_match_xg": 0, "shotmap_estimated_xg_matches": 0,
                    "measured_shot_xg_count": 0, "estimated_shot_xg_count": 0,
                    "unknown_shot_xg_flag_count": 0, "shootout_shots_excluded": 0,
                    "xg_reconciliation_matches": 0, "xg_reconciliation_within_0_05": 0,
                    "xg_abs_diff_sum": 0.0, "lineups_confirmed": 0,
                    "lineups_predicted": 0, "lineups_missing_or_partial": 0,
                    "odds_consensus_available": 0, "unavailable_players_known": 0,
                    "teams_with_squad_availability": 0, "teams_with_empty_squad": 0,
                    "squad_players_returned": 0,
                    "squad_players_injured": 0, "squad_players_doubtful": 0,
                    "squad_players_suspended": 0,
                })
                league_team_ids_seen = set()
                for event in events:
                    event_id = get_id(event)
                    if (not event_id or event_id in seen_event_ids or event_count >= max_events or
                        (max_events_per_league is not None and events_seen_by_league[canonical] >= max_events_per_league)):
                        continue
                    seen_event_ids.add(event_id)
                    event_count += 1
                    events_seen_by_league[canonical] += 1
                    league_metrics["events_sampled"] += 1
                    manifest["events_seen"] += 1
                    try:
                        detail = fetch(f"event_{event_id}_detail", f"/events/{event_id}/")
                        detail_obj = object_data(detail)
                        manifest["event_details"] += 1
                        for side in ("home", "away"):
                            team_id = get_team_id(event, detail_obj, side)
                            if not team_id:
                                manifest["team_ids_missing"] += 1
                                continue
                            new_team_for_league = team_id not in league_team_ids_seen
                            league_team_ids_seen.add(team_id)
                            if team_id not in squad_cache:
                                try:
                                    squad_payload = fetch(
                                        f"team_{team_id}_squad",
                                        f"/teams/{team_id}/squad/",
                                    )
                                    squad_cache[team_id] = summarize_squad_availability(squad_payload)
                                    squad_summary = squad_cache[team_id]
                                    if squad_summary["players"] > 0:
                                        manifest["teams_with_squad_availability"] += 1
                                    else:
                                        manifest["teams_with_empty_squad"] += 1
                                    manifest["squad_players_returned"] += squad_summary["players"]
                                    manifest["squad_players_available"] += squad_summary["available"]
                                    manifest["squad_players_injured"] += squad_summary["injured"]
                                    manifest["squad_players_doubtful"] += squad_summary["doubtful"]
                                    manifest["squad_players_suspended"] += squad_summary["suspended"]
                                    manifest["squad_players_unknown"] += squad_summary["unknown"]
                                    manifest["squad_injury_type_present"] += squad_summary["injury_type_present"]
                                    manifest["squad_expected_return_present"] += squad_summary["expected_return_present"]
                                except BSDError as squad_error:
                                    manifest["squad_endpoint_errors"] += 1
                                    manifest["errors"].append({"team_id": team_id, "error": str(squad_error)})
                                    if "RATE_LIMIT" in str(squad_error):
                                        manifest["http_429"] = True
                                        raise
                            if team_id in squad_cache and new_team_for_league:
                                if squad_cache[team_id]["players"] > 0:
                                    league_metrics["teams_with_squad_availability"] += 1
                                else:
                                    league_metrics["teams_with_empty_squad"] += 1
                                league_metrics["squad_players_returned"] += squad_cache[team_id]["players"]
                                league_metrics["squad_players_injured"] += squad_cache[team_id]["injured"]
                                league_metrics["squad_players_doubtful"] += squad_cache[team_id]["doubtful"]
                                league_metrics["squad_players_suspended"] += squad_cache[team_id]["suspended"]
                        unavailable = detail_obj.get("unavailable_players")
                        if "unavailable_players" in detail_obj and unavailable is not None:
                            manifest["unavailable_players_known"] += 1
                            league_metrics["unavailable_players_known"] += 1
                        if unavailable:
                            manifest["unavailable_players_nonempty"] += 1
                        stats = fetch(f"event_{event_id}_stats", f"/events/{event_id}/stats/")
                        stats_obj = object_data(stats)
                        if stats_obj.get("stats"):
                            manifest["stats_available"] += 1
                        if stats_obj.get("xg_estimated") is True:
                            manifest["shotmap_estimated_xg_matches"] += 1
                            league_metrics["shotmap_estimated_xg_matches"] += 1
                        shotmap = stats_obj.get("shotmap")
                        if isinstance(shotmap, list) and shotmap:
                            manifest["shotmaps_nonempty"] += 1
                            manifest["shotmap_shots_returned"] += len(shotmap)
                            league_metrics["shotmaps_nonempty"] += 1
                            league_metrics["shotmap_shots_returned"] += len(shotmap)
                            if not manifest["shotmap_first_item_keys"] and isinstance(shotmap[0], dict):
                                manifest["shotmap_first_item_keys"] = sorted(str(k) for k in shotmap[0].keys())
                            xg_fields = ("xg", "expected_goals", "expectedGoals", "shot_xg", "xG")
                            field_counts = Counter(manifest["shotmap_xg_field_counts"])
                            for shot in shotmap:
                                if not isinstance(shot, dict):
                                    continue
                                for field in xg_fields:
                                    value = numeric_xg(shot.get(field))
                                    if value is not None:
                                        field_counts[field] += 1
                                        manifest["shotmap_shots_with_nonnull_xg"] += 1
                                        league_metrics["shotmap_shots_with_nonnull_xg"] += 1
                                        break
                            manifest["shotmap_xg_field_counts"] = dict(field_counts)
                        match_xg_info = match_level_xg_details(stats_obj)
                        shot_xg_info = shotmap_xg_details(shotmap)
                        match_xg = match_xg_info["total"]
                        shot_xg = shot_xg_info["total"]
                        manifest["estimated_shot_xg_count"] += shot_xg_info["estimated_count"]
                        manifest["measured_shot_xg_count"] += shot_xg_info["measured_count"]
                        manifest["unknown_shot_xg_flag_count"] += shot_xg_info["unknown_flag_count"]
                        manifest["shootout_shots_excluded"] += shot_xg_info["shootout_count"]
                        league_metrics["estimated_shot_xg_count"] += shot_xg_info["estimated_count"]
                        league_metrics["measured_shot_xg_count"] += shot_xg_info["measured_count"]
                        league_metrics["unknown_shot_xg_flag_count"] += shot_xg_info["unknown_flag_count"]
                        league_metrics["shootout_shots_excluded"] += shot_xg_info["shootout_count"]
                        if match_xg is not None:
                            manifest["matches_with_match_level_xg"] += 1
                            manifest["match_level_xg_sum"] += match_xg
                            league_metrics["matches_with_match_level_xg"] += 1
                            if match_xg_info["measured"]:
                                manifest["matches_with_measured_match_xg"] += 1
                                league_metrics["matches_with_measured_match_xg"] += 1
                        if shot_xg is not None:
                            manifest["matches_with_shotmap_xg"] += 1
                            manifest["shotmap_xg_sum"] += shot_xg
                            league_metrics["matches_with_shotmap_xg"] += 1
                        # Reconcile only when both aggregates are explicitly measured.
                        # Mixed or estimated feeds remain separate, never silently pooled.
                        minute_xg_info = xg_per_minute_totals(stats_obj)
                        if minute_xg_info["total"] is not None:
                            manifest["matches_with_xg_per_minute"] += 1
                        audit_row = {
                            "league": canonical,
                            "event_id": str(event_id),
                            "event_date_utc": event.get("event_date") or event.get("date") or event.get("start_time") or event.get("kickoff"),
                            "match_xg_home": match_xg_info.get("home"),
                            "match_xg_away": match_xg_info.get("away"),
                            "shotmap_xg_home": shot_xg_info.get("home_total"),
                            "shotmap_xg_away": shot_xg_info.get("away_total"),
                            "xg_per_minute_home": minute_xg_info["home"],
                            "xg_per_minute_away": minute_xg_info["away"],
                            "xg_per_minute_buckets": minute_xg_info["buckets"],
                            "shotmap_shots_with_xg": shot_xg_info["count"],
                            "measured_shots": shot_xg_info["measured_count"],
                            "estimated_shots": shot_xg_info["estimated_count"],
                            "unknown_xg_flags": shot_xg_info["unknown_flag_count"],
                            "shootout_shots_excluded": shot_xg_info["shootout_count"],
                            "unknown_shot_sides": shot_xg_info["unknown_side_count"],
                            "duplicate_shot_rows": shot_xg_info["duplicate_shot_rows"],
                            "duplicate_shot_keys": shot_xg_info["duplicate_shot_keys"],
                            "duplicate_shot_xg_sum": shot_xg_info["duplicate_shot_xg_sum"],
                            "root_xg_estimated": stats_obj.get("xg_estimated"),
                        }
                        if match_xg is not None and shot_xg is not None:
                            audit_row["match_xg_total"] = match_xg
                            audit_row["shotmap_xg_total"] = shot_xg
                            audit_row["absolute_difference"] = abs(match_xg - shot_xg)
                        if minute_xg_info["total"] is not None and shot_xg is not None:
                            minute_diff = abs(minute_xg_info["total"] - shot_xg)
                            audit_row["xg_per_minute_vs_shotmap_abs_diff"] = minute_diff
                            manifest["xg_per_minute_reconciliation_matches"] += 1
                            manifest["xg_per_minute_abs_diff_sum"] += minute_diff
                            if minute_diff <= 0.05:
                                manifest["xg_per_minute_within_0_05"] += 1
                        manifest["xg_audit_rows"].append(audit_row)
                        if (match_xg is not None and shot_xg is not None
                                and match_xg_info["measured"]
                                and shot_xg_info["estimated_count"] == 0
                                and shot_xg_info["unknown_flag_count"] == 0):
                            difference = abs(match_xg - shot_xg)
                            manifest["xg_reconciliation_matches"] += 1
                            manifest["xg_abs_diff_sum"] += difference
                            league_metrics["xg_reconciliation_matches"] += 1
                            league_metrics["xg_abs_diff_sum"] += difference
                            if difference <= 0.05:
                                manifest["xg_reconciliation_within_0_05"] += 1
                                league_metrics["xg_reconciliation_within_0_05"] += 1
                        lineup = fetch(f"event_{event_id}_lineups", f"/events/{event_id}/lineups/")
                        lineup_obj = object_data(lineup)
                        lineup_status = str(lineup_obj.get("lineup_status") or "").casefold()
                        if lineup_status == "confirmed":
                            # BSD documents lineup_status as the authoritative
                            # state and lineups as the published teamsheet payload.
                            if lineup_obj.get("lineups") is not None:
                                manifest["lineups_confirmed_status_available"] += 1
                                league_metrics["lineups_confirmed"] += 1
                            else:
                                manifest["lineups_missing_or_partial"] += 1
                        elif lineup_status == "predicted":
                            manifest["lineups_predicted"] += 1
                            league_metrics["lineups_predicted"] += 1
                        else:
                            manifest["lineups_missing_or_partial"] += 1
                            league_metrics["lineups_missing_or_partial"] += 1
                        odds = fetch(f"event_{event_id}_odds", f"/events/{event_id}/odds/")
                        if items(odds) or object_data(odds).get("odds"):
                            manifest["odds_consensus_available"] += 1
                            league_metrics["odds_consensus_available"] += 1
                    except BSDError as exc:
                        manifest["errors"].append({"event_id": event_id, "error": str(exc)})
                        if "RATE_LIMIT" in str(exc):
                            manifest["http_429"] = True
                            raise
            except BSDError as exc:
                manifest["errors"].append({"league": canonical, "error": str(exc)})
                if "RATE_LIMIT" in str(exc):
                    manifest["http_429"] = True
                    raise
    except BSDError:
        pass

    manifest["completed_at_utc"] = utc_now()
    manifest["acceptance"] = {
        "all_five_leagues_resolved": all(x.get("status") == "MATCHED" for x in manifest["leagues"].values())
                                      and len(manifest["leagues"]) == 5,
        "provider_fields_are_not_merged": True,
        "predicted_lineups_are_not_confirmed": True,
        "missing_values_are_not_zero": True,
        "bookmaker_level_odds_free": False,
        "shot_level_xg_is_match_coverage_dependent": True,
        "injury_field_is_optional_and_may_be_null": True,
        "raw_payloads_persisted_only_in_runner_temp": True,
        "raw_response_hashes_cover_exact_http_body_bytes": all(r.get("hash_scope") == "exact_http_response_body_bytes" for r in manifest["records"]),
    }
    (out / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    summary = {k: manifest[k] for k in (
        "created_at_utc", "completed_at_utc", "window_utc", "leagues",
        "events_seen", "event_details", "stats_available", "shotmaps_nonempty",
        "shotmap_shots_returned", "shotmap_shots_with_nonnull_xg",
        "matches_with_match_level_xg", "matches_with_shotmap_xg",
        "matches_with_measured_match_xg", "measured_shot_xg_count",
        "estimated_shot_xg_count", "unknown_shot_xg_flag_count",
        "shootout_shots_excluded",
        "xg_reconciliation_matches", "xg_reconciliation_within_0_05",
        "xg_abs_diff_sum", "shotmap_xg_sum", "match_level_xg_sum",
        "matches_with_xg_per_minute", "xg_per_minute_reconciliation_matches",
        "xg_per_minute_within_0_05", "xg_per_minute_abs_diff_sum",
        "shotmap_xg_field_counts", "shotmap_first_item_keys", "xg_audit_rows", "fixture_status_filter",
        "lineups_confirmed_status_available", "lineups_predicted",
        "lineups_missing_or_partial", "odds_consensus_available",
        "unavailable_players_known", "unavailable_players_nonempty",
        "shotmap_estimated_xg_matches", "team_ids_missing",
        "teams_with_squad_availability", "teams_with_empty_squad", "squad_players_returned",
        "squad_players_available", "squad_players_injured", "squad_players_doubtful",
        "squad_players_suspended", "squad_players_unknown",
        "squad_injury_type_present", "squad_expected_return_present",
        "squad_endpoint_errors", "http_429", "acceptance",
    )}
    summary["error_count"] = len(manifest["errors"])
    summary["raw_payload_count"] = len(manifest["records"])
    (out / "sanitized_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False))
    return manifest


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--from", dest="start", required=True)
    p.add_argument("--to", dest="end", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--max-events", type=int, default=40)
    p.add_argument("--max-events-per-league", type=int, default=None)
    p.add_argument("--status", choices=("upcoming", "finished", "all"), default="upcoming")
    p.add_argument("--delay", type=float, default=0.1)
    args = p.parse_args()
    key = os.environ.get("BSD_API_KEY", "").strip()
    if not key:
        raise SystemExit("BSD_API_KEY is required; never place it in repository files or chat.")
    result = collect(date.fromisoformat(args.start), date.fromisoformat(args.end),
                     Path(args.out), key, args.max_events, args.delay, args.status, args.max_events_per_league)
    if result["http_429"]:
        raise SystemExit("BSD_RATE_LIMIT: stopped without retrying or exceeding provider limits.")
    if not result["acceptance"]["all_five_leagues_resolved"]:
        raise SystemExit("BSD_COVERAGE_INCOMPLETE: one or more target league mappings/current seasons unresolved.")


if __name__ == "__main__":
    main()
