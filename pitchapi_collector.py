#!/usr/bin/env python3
"""PitchAPI raw collector. Requires PITCHAPI_API_KEY; stores raw payloads, never edits forecasts."""
from __future__ import annotations
import argparse, hashlib, json, os, time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

BASE = "https://api.pitchapi.dev/v1"
MATCH_ENDPOINTS = ("", "/shots", "/lineups", "/stats", "/events", "/players", "/advanced")

class PitchAPIError(RuntimeError):
    pass

def utc_now():
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")

def request_json(path: str, api_key: str, timeout: int = 30):
    req = Request(BASE + path, headers={"X-API-KEY": api_key, "Accept": "application/json"})
    try:
        with urlopen(req, timeout=timeout) as response:
            raw = response.read()
            payload = json.loads(raw.decode("utf-8"))
            if isinstance(payload, dict) and "error" in payload and not payload.get("data"):
                err = payload.get("error")
                if isinstance(err, dict):
                    payload["_collector_status"] = err.get("code", "PROVIDER_ERROR_ENVELOPE")
                    payload["_collector_message"] = err.get("message")
                    payload["_provider_request_id"] = err.get("request_id") or payload.get("request_id")
                else:
                    payload["_collector_status"] = "PROVIDER_ERROR_ENVELOPE"
                    payload["_collector_message"] = str(err)
            return payload, response.status, dict(response.headers)
    except HTTPError as exc:
        body = exc.read().decode("utf-8", "replace")
        if exc.code == 429:
            raise PitchAPIError(f"RATE_LIMIT status=429 retry_after={exc.headers.get('Retry-After')} body={body[:500]}")
        if exc.code == 404:
            try:
                parsed = json.loads(body)
            except json.JSONDecodeError:
                parsed = {"raw_error_body": body}
            err = parsed.get("error", {}) if isinstance(parsed, dict) else {}
            code = err.get("code") if isinstance(err, dict) else None
            message = err.get("message") if isinstance(err, dict) else None
            parsed["_collector_status"] = code or "HTTP_404_UNCLASSIFIED"
            parsed["_collector_message"] = message
            parsed["_http_status"] = 404
            return parsed, 404, dict(exc.headers)
        raise PitchAPIError(f"HTTP_{exc.code}: {body[:1000]}") from exc
    except (URLError, TimeoutError) as exc:
        raise PitchAPIError(f"NETWORK_ERROR: {exc}") from exc

def persist(root: Path, source_key: str, payload, retrieved_at: str, status: int, headers: dict):
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    digest = hashlib.sha256(raw).hexdigest()
    safe = source_key.replace("/", "__").replace(":", "_")
    path = root / "raw" / f"{safe}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(raw)
    return {"source": "pitchapi", "source_key": source_key, "path": str(path),
            "retrieved_at_utc": retrieved_at, "http_status": status,
            "sha256": digest, "bytes": len(raw),
            "quota_remaining": headers.get("X-Quota-Remaining"),
            "quota_reset_seconds": headers.get("X-Quota-Reset"),
            "provider_request_id": payload.get("request_id") or payload.get("_provider_request_id"),
            "collector_status": payload.get("_collector_status"),
            "collector_message": payload.get("_collector_message")}

# Exact provider competition IDs, verified against 2026/27 team identities.
# Unknown IDs fail closed even if their display name duplicates a target league.
TARGET_LEAGUES_BY_ID = {
    "l_4WFCIZ": "Premier League",
    "l_0ErfuF": "La Liga",
    "l_1Isor4": "Bundesliga",
    "l_0ALvwF": "Serie A",
    "l_3FJFUl": "Ligue 1",
}

def match_league_name(match):
    for key in ("league","competition","tournament"):
        value=match.get(key)
        if isinstance(value,str): return value.strip()
        if isinstance(value,dict):
            name=value.get("name") or value.get("display_name")
            if name: return str(name).strip()
    for key in ("league_name","competition_name","tournament_name"):
        if match.get(key): return str(match[key]).strip()
    return None

def match_league_id(match):
    for key in ("league", "competition", "tournament"):
        value = match.get(key)
        if isinstance(value, dict) and value.get("id"):
            return str(value["id"])
    for key in ("league_id", "competition_id", "tournament_id"):
        if match.get(key):
            return str(match[key])
    return None

def is_target_league(match):
    league_id = match_league_id(match)
    expected = TARGET_LEAGUES_BY_ID.get(league_id)
    if not expected:
        return False
    # Name is a secondary sanity check, never the primary competition key.
    name = match_league_name(match)
    if not name:
        return False
    aliases = {
        "Premier League": {"premier league"},
        "La Liga": {"la liga", "laliga"},
        "Bundesliga": {"bundesliga"},
        "Serie A": {"serie a", "serie a tim"},
        "Ligue 1": {"ligue 1", "ligue 1 uber eats"},
    }
    return name.casefold() in aliases[expected]

def parse_kickoff_utc(summary_payload):
    """Return a verified UTC kickoff from a match-summary payload, or None."""
    data = summary_payload.get("data") if isinstance(summary_payload, dict) else None
    if not isinstance(data, dict):
        return None
    day, clock = data.get("date"), data.get("time_utc")
    if isinstance(clock, str) and isinstance(day, str):
        # Provider commonly returns a date plus a separate HH:MM:SS UTC field.
        try:
            if "T" in clock:
                parsed = datetime.fromisoformat(clock.replace("Z", "+00:00"))
            else:
                parsed = datetime.fromisoformat(f"{day}T{clock.replace('Z', '')}+00:00")
            if parsed.tzinfo is None:
                parsed = parsed.replace(tzinfo=timezone.utc)
            return parsed.astimezone(timezone.utc)
        except ValueError:
            return None
    if isinstance(clock, str):
        try:
            parsed = datetime.fromisoformat(clock.replace("Z", "+00:00"))
            return parsed.astimezone(timezone.utc) if parsed.tzinfo else None
        except ValueError:
            return None
    if isinstance(day, str):
        try:
            parsed = datetime.fromisoformat(day.replace("Z", "+00:00"))
            return parsed.astimezone(timezone.utc) if parsed.tzinfo else None
        except ValueError:
            return None
    return None

def collect(start: date, end: date, out: Path, api_key: str, delay: float = 0.15, endpoints=None, fixture_status: str = "all", lineup_max_hours: float | None = None):
    if end < start:
        raise ValueError("--to must be on or after --from")
    if fixture_status not in {"all", "played", "upcoming"}:
        raise ValueError("--status must be all, played, or upcoming")
    out.mkdir(parents=True, exist_ok=True)
    manifest = {"schema": "pitchapi-raw-snapshot-v1", "created_at_utc": utc_now(),
                "window": {"from": start.isoformat(), "to": end.isoformat()},
                "records": [], "matches_seen": 0, "matches_skipped_unclassified_or_out_of_scope": 0, "league_counts": {name: 0 for name in TARGET_LEAGUES_BY_ID.values()}, "data_shape_errors": [], "errors": []}
    selected = tuple(endpoints or ("summary", "shots", "lineups", "stats", "events", "players", "advanced"))
    endpoint_map = {"summary": "", "shots": "/shots", "lineups": "/lineups", "stats": "/stats", "events": "/events", "players": "/players", "advanced": "/advanced"}
    unknown = sorted(set(selected) - set(endpoint_map))
    if unknown or not selected:
        raise ValueError(f"Unsupported or empty endpoint selection: {unknown}")
    suffixes = tuple(endpoint_map[name] for name in selected)
    if lineup_max_hours is not None:
        if lineup_max_hours <= 0:
            raise ValueError("--lineup-max-hours must be positive")
        if "/lineups" in suffixes and "" not in suffixes:
            raise ValueError("A lineup time window requires the summary endpoint to verify kickoff")
    manifest["lineup_window"] = {"max_hours_before_kickoff": lineup_max_hours} if lineup_max_hours is not None else None
    manifest["lineups_skipped_outside_window"] = 0
    manifest["lineups_skipped_unverified_kickoff"] = 0
    seen = set()
    day = start
    while day <= end:
        stamp = utc_now()
        date_endpoint = f"/date/{day.isoformat()}?status={fixture_status}"
        try:
            payload, http_status, headers = request_json(date_endpoint, api_key)
        except PitchAPIError as exc:
            # Preserve a machine-readable failure manifest even when the very first
            # fixture-list request is rate-limited or unavailable.
            manifest["errors"].append({
                "source_key": date_endpoint,
                "retrieved_at_utc": stamp,
                "error": str(exc),
            })
            if "status=429" in str(exc):
                manifest["stopped_on_rate_limit"] = True
                manifest["rate_limit_stage"] = "fixture_date_index"
            else:
                manifest["stopped_on_request_error"] = True
                manifest["request_error_stage"] = "fixture_date_index"
            break
        manifest["records"].append(persist(out, f"date/{day.isoformat()}", payload, stamp, http_status, headers))
        data = payload.get("data") if isinstance(payload, dict) else None
        matches = data.get("matches") if isinstance(data, dict) else None
        if not isinstance(matches, list):
            manifest["data_shape_errors"].append({
                "source_key": f"date/{day.isoformat()}",
                "retrieved_at_utc": stamp,
                "error": "Expected success envelope data.matches to be a list; response was not treated as an empty fixture day.",
                "top_level_keys": sorted(payload.keys()) if isinstance(payload, dict) else [],
                "data_type": type(data).__name__,
            })
            day += timedelta(days=1)
            continue
        for match in matches:
            if not isinstance(match,dict) or not is_target_league(match):
                manifest["matches_skipped_unclassified_or_out_of_scope"] += 1
                continue
            match_id = match.get("id")
            if not match_id or match_id in seen:
                continue
            seen.add(match_id)
            manifest["matches_seen"] += 1
            league_name = TARGET_LEAGUES_BY_ID[match_league_id(match)]
            manifest["league_counts"][league_name] = manifest["league_counts"].get(league_name, 0) + 1
            summary_payload = None
            for suffix in suffixes:
                if suffix == "/lineups" and lineup_max_hours is not None:
                    kickoff_at = parse_kickoff_utc(summary_payload) if summary_payload is not None else None
                    now = datetime.now(timezone.utc)
                    if kickoff_at is None:
                        manifest["lineups_skipped_unverified_kickoff"] += 1
                        manifest["errors"].append({"source_key": f"matches/{match_id}/lineups", "retrieved_at_utc": utc_now(),
                                                   "error": "LINEUP_SKIPPED_KICKOFF_UNVERIFIED"})
                        continue
                    hours = (kickoff_at - now).total_seconds() / 3600
                    if hours <= 0 or hours > lineup_max_hours:
                        manifest["lineups_skipped_outside_window"] += 1
                        continue
                stamp = utc_now()
                endpoint = f"/matches/{quote(str(match_id), safe='')}{suffix}"
                try:
                    detail, code, hdr = request_json(endpoint, api_key)
                    manifest["records"].append(persist(out, endpoint.lstrip("/"), detail, stamp, code, hdr))
                    if suffix == "":
                        summary_payload = detail
                except PitchAPIError as exc:
                    manifest["errors"].append({"source_key": endpoint, "retrieved_at_utc": stamp, "error": str(exc)})
                    if "status=429" in str(exc):
                        manifest["stopped_on_rate_limit"] = True
                        break
                time.sleep(max(0.0, delay))
            if manifest.get("stopped_on_rate_limit"):
                break
        if manifest.get("stopped_on_rate_limit"):
            break
        day += timedelta(days=1)
    manifest["completed_at_utc"] = utc_now()
    target = out / "manifest.json"
    target.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"matches_seen": manifest["matches_seen"], "skipped": manifest["matches_skipped_unclassified_or_out_of_scope"], "payloads": len(manifest["records"]),
                      "league_counts": manifest["league_counts"], "data_shape_errors": len(manifest["data_shape_errors"]),
                      "errors": len(manifest["errors"]), "stopped_on_rate_limit": manifest.get("stopped_on_rate_limit", False),
                      "manifest": str(target)}, ensure_ascii=False))
    return manifest

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--from", dest="start", required=True, help="UTC calendar date YYYY-MM-DD")
    parser.add_argument("--to", dest="end", required=True, help="UTC calendar date YYYY-MM-DD")
    parser.add_argument("--out", default="pitchapi_snapshots")
    parser.add_argument("--delay", type=float, default=0.15)
    parser.add_argument("--status", choices=("all", "played", "upcoming"), default="all", help="Fixture status filter; use upcoming to avoid collecting already-played matches.")
    parser.add_argument("--endpoints", default="summary,shots", help="Comma-separated endpoints: summary,shots,lineups,stats,events,players,advanced")
    parser.add_argument("--lineup-max-hours", type=float, default=None,
                        help="Only request lineups when verified summary kickoff is within this many hours; requires summary.")
    args = parser.parse_args()
    key = os.environ.get("PITCHAPI_API_KEY")
    if not key:
        parser.error("Set PITCHAPI_API_KEY as an environment variable or GitHub Actions secret; never pass it on the command line.")
    selected = tuple(x.strip() for x in args.endpoints.split(",") if x.strip())
    collect(date.fromisoformat(args.start), date.fromisoformat(args.end), Path(args.out), key, args.delay, selected, args.status, args.lineup_max_hours)

if __name__ == "__main__":
    main()
