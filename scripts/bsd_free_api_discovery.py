#!/usr/bin/env python3
"""BSD free Football API discovery/audit collector.

Never commit the token or raw response payloads. Set BSD_API_KEY in the
runtime environment. This script only performs GET requests and writes a
sanitized audit manifest plus optional raw responses to a private output dir.
"""
from __future__ import annotations

import hashlib
import json
import os
import pathlib
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

BASE = "https://sports.bzzoiro.com/api/v2"
IST = ZoneInfo("Europe/Istanbul")
OUT = pathlib.Path(os.environ.get("BSD_OUTPUT_DIR", "bsd_private_audit"))
SAVE_RAW = os.environ.get("BSD_SAVE_RAW", "0") == "1"


def now_pair():
    now = datetime.now(timezone.utc)
    return now.isoformat(), now.astimezone(IST).isoformat()


def get_json(path: str, params: dict | None = None, auth: bool = True):
    query = urllib.parse.urlencode(params or {})
    url = f"{BASE}{path}" + (f"?{query}" if query else "")
    headers = {"Accept": "application/json", "User-Agent": "ufukblt-bsd-audit/1.0"}
    token = os.environ.get("BSD_API_KEY")
    if auth:
        if not token:
            raise RuntimeError("BSD_API_KEY is missing; no request was sent.")
        headers["Authorization"] = f"Token {token}"
    req = urllib.request.Request(url, headers=headers, method="GET")
    observed_utc, observed_istanbul = now_pair()
    try:
        with urllib.request.urlopen(req, timeout=30) as response:
            raw = response.read()
            status = response.status
            response_headers = dict(response.headers.items())
    except urllib.error.HTTPError as exc:
        raw = exc.read()
        status = exc.code
        response_headers = dict(exc.headers.items()) if exc.headers else {}
    digest = hashlib.sha256(raw).hexdigest()
    try:
        payload = json.loads(raw.decode("utf-8"))
    except Exception:
        payload = {"_parse_error": True, "_body_bytes": len(raw)}
    result = {
        "path": path, "query": params or {}, "http_status": status,
        "observed_at_utc": observed_utc, "observed_at_istanbul": observed_istanbul,
        "response_bytes": len(raw), "response_sha256": digest,
        "rate_limit": response_headers.get("RateLimit"),
        "rate_limit_policy": response_headers.get("RateLimit-Policy"),
        "cache_status": response_headers.get("X-Cache-Status"),
        "payload": payload,
    }
    if SAVE_RAW:
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / f"{digest}.response").write_bytes(raw)
        result["private_raw_file"] = f"{digest}.response"
    return result


def rows(payload):
    if isinstance(payload, dict):
        if isinstance(payload.get("results"), list):
            return payload["results"]
        if isinstance(payload.get("data"), list):
            return payload["data"]
    return payload if isinstance(payload, list) else []


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    token_present = bool(os.environ.get("BSD_API_KEY"))
    audit = {
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "created_at_istanbul": datetime.now(timezone.utc).astimezone(IST).isoformat(),
        "token_present": token_present,
        "policy": "GET-only; no paid endpoints; no database writes; no token in output",
        "requests": [],
    }
    # Public coverage endpoint first; no authentication required.
    coverage = get_json("/coverage/", {"sport": "football"}, auth=False)
    audit["requests"].append(coverage)
    if coverage["http_status"] != 200:
        raise SystemExit(f"Public coverage request failed: HTTP {coverage['http_status']}")
    if not token_present:
        target = OUT / "bsd_public_coverage_audit.json"
        target.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"Saved public-only audit: {target}")
        print("Set BSD_API_KEY to continue authenticated league/season discovery.")
        return

    # Dynamic discovery: do not hardcode league or season IDs.
    league_page = get_json("/leagues/", {"limit": 200, "offset": 0})
    audit["requests"].append(league_page)
    if league_page["http_status"] != 200:
        raise SystemExit(f"League discovery failed: HTTP {league_page['http_status']}")
    league_rows = rows(league_page["payload"])
    targets = ("premier league", "la liga", "bundesliga", "serie a", "ligue 1")
    matched = []
    for league in league_rows:
        label = " ".join(str(league.get(k, "")) for k in ("name", "title", "country", "slug")).lower()
        if any(term in label for term in targets):
            matched.append(league)
    season_results = []
    for league in matched:
        league_id = league.get("id")
        if league_id is None:
            continue
        season = get_json(f"/leagues/{league_id}/season/")
        audit["requests"].append(season)
        season_results.append({"league": league, "season_response": season})
        time.sleep(0.25)

    audit["matched_leagues_and_seasons"] = season_results
    target = OUT / "bsd_authenticated_discovery_audit.json"
    target.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Saved private audit: {target}")
    print("Review each season's year/is_current fields before any event polling.")


if __name__ == "__main__":
    main()
