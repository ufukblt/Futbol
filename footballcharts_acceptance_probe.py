#!/usr/bin/env python3
"""Read-only, sanitized Football Charts Phase-1 source acceptance probe."""
from __future__ import annotations
import argparse, hashlib, json, os, sys, time
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

BASE = "https://api.football-charts.com/api/v1"
LEAGUES = {
    "Premier League": "premier",
    "La Liga": "spain1",
    "Bundesliga": "germany1",
    "Serie A": "italy1",
    "Ligue 1": "france1",
}
ATTRIBUTION = "Data by football-charts.com"


def utcnow():
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def parse_utc(value):
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if dt.tzinfo is None or dt.utcoffset() is None:
            return None
        return dt.astimezone(timezone.utc)
    except ValueError:
        return None


def request_json(path, api_key, timeout=25):
    headers = {
        "Accept": "application/json",
        "User-Agent": "V64-Phase1-FootballCharts-Acceptance/1.0",
    }
    if api_key:
        headers["Authorization"] = "Bearer " + api_key
    req = Request(BASE + path, headers=headers)
    captured = utcnow()
    try:
        with urlopen(req, timeout=timeout) as response:
            raw, status = response.read(), response.status
    except HTTPError as exc:
        raw, status = exc.read(), exc.code
    except (URLError, TimeoutError) as exc:
        return {"http_status": None, "error_type": type(exc).__name__,
                "captured_at_utc": captured, "sha256": None}, None
    digest = hashlib.sha256(raw).hexdigest()
    try:
        payload = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        payload = None
    result = {"http_status": status, "captured_at_utc": captured, "sha256": digest}
    if isinstance(payload, dict):
        result["source_url"] = payload.get("source_url")
        result["attribution"] = payload.get("attribution")
        fetched = payload.get("fetched_at")
        result["provider_fetched_at_utc"] = fetched if parse_utc(fetched) else None
        result["error_code"] = payload.get("error") or payload.get("code")
    else:
        result["error_type"] = "INVALID_JSON_OR_ENVELOPE"
    return result, payload


def extract_matches(payload):
    if not isinstance(payload, dict):
        return []
    value = payload.get("matches")
    return value if isinstance(value, list) else []


def valid_nonnegative(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and value >= 0


def match_stats(match):
    stats = match.get("stats")
    if not isinstance(stats, dict):
        return None, None
    home, away = stats.get("home"), stats.get("away")
    if not isinstance(home, dict) or not isinstance(away, dict):
        return None, None
    return home, away


def summarize_results(matches):
    team_history = defaultdict(list)
    xg_complete = stats_complete = corners_complete = shots_complete = cards_complete = 0
    source_record_timestamps = 0
    for match in matches:
        home_name, away_name = match.get("homeTeam"), match.get("awayTeam")
        kickoff_dt = parse_utc(match.get("kickoff_utc"))
        if any(parse_utc(match.get(key)) for key in ("updated_at", "source_updated_at", "last_updated_at")):
            source_record_timestamps += 1
        home, away = match_stats(match)
        if home is None or away is None:
            continue
        stats_complete += 1
        hxg, axg = home.get("xg"), away.get("xg")
        if valid_nonnegative(hxg) and valid_nonnegative(axg):
            xg_complete += 1
            if home_name and kickoff_dt:
                team_history[str(home_name)].append((kickoff_dt, float(hxg), float(axg)))
            if away_name and kickoff_dt:
                team_history[str(away_name)].append((kickoff_dt, float(axg), float(hxg)))
        if valid_nonnegative(home.get("corners")) and valid_nonnegative(away.get("corners")):
            corners_complete += 1
        if valid_nonnegative(home.get("shots")) and valid_nonnegative(away.get("shots")):
            shots_complete += 1
        if valid_nonnegative(home.get("yellow_cards")) and valid_nonnegative(away.get("yellow_cards")):
            cards_complete += 1

    teams_five = 0
    for history in team_history.values():
        history.sort(key=lambda row: row[0], reverse=True)
        if len(history) >= 5:
            teams_five += 1
    return {
        "finished_matches_seen": len(matches),
        "matches_with_stats": stats_complete,
        "matches_with_complete_team_xg": xg_complete,
        "team_xg_coverage_rate": round(xg_complete / len(matches), 4) if matches else None,
        "matches_with_both_corners": corners_complete,
        "matches_with_both_shot_totals": shots_complete,
        "matches_with_both_yellow_card_totals": cards_complete,
        "teams_with_five_complete_xg_matches": teams_five,
        "teams_seen_with_complete_xg": len(team_history),
        "match_record_update_timestamp_count": source_record_timestamps,
    }


def run_probe(api_key, season="2026-2027", delay=0.15):
    report = {
        "schema": "footballcharts-phase1-acceptance-v1",
        "provider": "Football Charts",
        "access_mode": "authenticated_key" if api_key else "no_key_public_25_per_day",
        "started_at_utc": utcnow(),
        "season": season,
        "raw_payloads_persisted": False,
        "provider_refresh_claim": "daily_about_06_00_utc",
        "match_level_update_timestamp_documented": False,
        "attribution_required": ATTRIBUTION,
        "by_league": {},
        "request_count": 0,
    }

    def call(path):
        report["request_count"] += 1
        result, payload = request_json(path, api_key)
        time.sleep(delay)
        return result, payload

    catalog_result, catalog_payload = call("/leagues/")
    report["catalog_endpoint"] = catalog_result
    catalog_rows = catalog_payload.get("leagues", []) if isinstance(catalog_payload, dict) else []
    catalog = {str(row.get("league")): row for row in catalog_rows
               if isinstance(row, dict) and row.get("league")}

    for league_name, code in LEAGUES.items():
        item = {
            "league_code": code,
            "catalog_match": code in catalog,
            "season_available": False,
            "results_endpoint": None,
            "fixtures_endpoint": None,
            "results": {},
            "fixtures_count": 0,
            "results_source_url": None,
            "fixtures_source_url": None,
            "attribution_verified": False,
        }
        catalog_row = catalog.get(code)
        if catalog_row:
            item["available_seasons"] = catalog_row.get("seasons", [])
            item["season_available"] = season in item["available_seasons"]
        query = urlencode({"season": season})
        result_meta, result_payload = call(f"/leagues/{code}/results/?{query}")
        item["results_endpoint"] = result_meta
        matches = extract_matches(result_payload)
        item["results"] = summarize_results(matches)
        item["results_source_url"] = result_meta.get("source_url")
        item["attribution_verified"] = result_meta.get("attribution") == ATTRIBUTION

        fixture_meta, fixture_payload = call(f"/leagues/{code}/fixtures/")
        item["fixtures_endpoint"] = fixture_meta
        fixtures = extract_matches(fixture_payload)
        item["fixtures_count"] = len(fixtures)
        item["fixtures_source_url"] = fixture_meta.get("source_url")
        item["fixtures_attribution_verified"] = fixture_meta.get("attribution") == ATTRIBUTION
        report["by_league"][league_name] = item

    report["finished_at_utc"] = utcnow()
    return report


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--season", default="2026-2027")
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    key = os.environ.get("FOOTBALL_CHARTS_API_KEY", "").strip()
    report = run_probe(key, args.season)
    output = Path(args.out)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
