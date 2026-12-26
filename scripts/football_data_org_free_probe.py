#!/usr/bin/env python3
"""Read-only, non-persistent coverage probe for football-data.org Free API.

Fetches 2026/27 fixtures/results for the five target leagues, emits only
sanitized aggregate metadata, and never writes provider payloads to disk.
"""
from __future__ import annotations

import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

API_BASE = "https://api.football-data.org/v4"
SEASON = int(os.environ.get("FOOTBALL_DATA_SEASON", "2026"))
LEAGUES = {
    "Premier League": "PL",
    "La Liga": "PD",
    "Bundesliga": "BL1",
    "Serie A": "SA",
    "Ligue 1": "FL1",
}
ATTRIBUTION = "Football data provided by the Football-Data.org API"


def summarize(payload: dict, league: str, code: str) -> dict:
    matches = payload.get("matches")
    if not isinstance(matches, list):
        raise ValueError(f"{code}: response has no matches array")
    statuses: dict[str, int] = {}
    dates: list[str] = []
    for match in matches:
        if not isinstance(match, dict):
            continue
        status = str(match.get("status") or "UNKNOWN")
        statuses[status] = statuses.get(status, 0) + 1
        utc_date = match.get("utcDate")
        if isinstance(utc_date, str) and utc_date:
            dates.append(utc_date)
    season = payload.get("competition", {}).get("currentSeason") or payload.get("filters", {})
    return {
        "league": league,
        "competition_code": code,
        "season_requested": f"{SEASON}-{SEASON + 1}",
        "match_count": len(matches),
        "status_counts": dict(sorted(statuses.items())),
        "first_kickoff_utc": min(dates) if dates else None,
        "last_kickoff_utc": max(dates) if dates else None,
        "response_has_result_set": isinstance(payload.get("resultSet"), dict),
    }


def request_league(code: str, token: str) -> dict:
    query = urllib.parse.urlencode({"season": str(SEASON)})
    url = f"{API_BASE}/competitions/{code}/matches?{query}"
    req = urllib.request.Request(
        url,
        headers={
            "X-Auth-Token": token,
            "Accept": "application/json",
            "User-Agent": "ufukblt-futbol-readonly-coverage-probe/1.0",
        },
        method="GET",
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as response:
            if response.status != 200:
                raise RuntimeError(f"{code}: unexpected HTTP {response.status}")
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        # Never print request headers, credentials, or a raw provider payload.
        raise RuntimeError(f"{code}: HTTP {exc.code}; check API key, tier access, and rate limit") from None
    except urllib.error.URLError as exc:
        raise RuntimeError(f"{code}: network error ({type(exc.reason).__name__})") from None


def self_test() -> None:
    sample = {
        "matches": [
            {"status": "FINISHED", "utcDate": "2026-08-15T14:00:00Z"},
            {"status": "SCHEDULED", "utcDate": "2027-05-15T14:00:00Z"},
        ],
        "resultSet": {"count": 2},
    }
    result = summarize(sample, "Test League", "TST")
    assert result["match_count"] == 2
    assert result["status_counts"] == {"FINISHED": 1, "SCHEDULED": 1}
    assert result["first_kickoff_utc"] == "2026-08-15T14:00:00Z"
    print("SELF_TEST=PASS")


def main() -> int:
    if "--self-test" in sys.argv:
        self_test()
        return 0
    token = os.environ.get("FOOTBALL_DATA_ORG_API_KEY", "").strip()
    if not token:
        print("PROBE=BLOCKED; missing GitHub Actions secret FOOTBALL_DATA_ORG_API_KEY")
        return 2

    summaries = []
    failures = []
    for index, (league, code) in enumerate(LEAGUES.items()):
        try:
            payload = request_league(code, token)
            summaries.append(summarize(payload, league, code))
        except (RuntimeError, ValueError, json.JSONDecodeError) as exc:
            failures.append(str(exc))
        if index < len(LEAGUES) - 1:
            time.sleep(6.5)  # Stay comfortably below the Free plan's 10 req/min.
    report = {
        "source": "football-data.org",
        "attribution": ATTRIBUTION,
        "observed_at_utc": datetime.now(timezone.utc).isoformat(),
        "season": f"{SEASON}-{SEASON + 1}",
        "mode": "READ_ONLY_AGGREGATE_PROBE_NO_RAW_PAYLOAD_STORAGE",
        "success_count": len(summaries),
        "expected_leagues": len(LEAGUES),
        "results": summaries,
        "failures": failures,
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if len(summaries) == len(LEAGUES) and not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
