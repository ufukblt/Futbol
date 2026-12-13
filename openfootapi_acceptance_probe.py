#!/usr/bin/env python3
"""Private, read-only OpenFootAPI Phase-1 acceptance probe.

Stores only sanitized counts, metadata, response hashes and timestamps; never raw payloads.
"""
from __future__ import annotations
import argparse, hashlib, json, os, sys, time
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

BASE = "https://openfootapi.com"
LEAGUES = {
    "Premier League": "comp_premier_league_eng",
    "La Liga": "comp_laliga_es",
    "Bundesliga": "comp_bundesliga_de",
    "Serie A": "comp_serie_a_it",
    "Ligue 1": "comp_ligue_1_fr",
}


def utcnow():
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def parse_dt(value):
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if dt.tzinfo is None or dt.utcoffset() is None:
            return None
        return dt.astimezone(timezone.utc)
    except ValueError:
        return None


def recursive_values(obj, keys):
    found = []
    if isinstance(obj, dict):
        for key, value in obj.items():
            if key in keys and value not in (None, "", [], {}):
                found.append(value)
            found.extend(recursive_values(value, keys))
    elif isinstance(obj, list):
        for value in obj:
            found.extend(recursive_values(value, keys))
    return found


def extract_meta(payload):
    meta = payload.get("meta") if isinstance(payload, dict) else None
    if not isinstance(meta, dict):
        meta = {}
    generated_keys = {"generatedAt", "generated_at", "generatedAtUtc", "generated_at_utc"}
    generated = recursive_values(meta, generated_keys)
    generated_at = next((value for value in generated if parse_dt(value)), None)
    sources = meta.get("sources")
    if sources is None:
        sources = []
    elif isinstance(sources, dict):
        sources = [{"name": key, **(value if isinstance(value, dict) else {"value": value})}
                   for key, value in sources.items()]
    elif not isinstance(sources, list):
        sources = [{"unparsed_type": type(sources).__name__}]
    source_names, licenses, source_urls = [], [], []
    source_timestamp_keys = {"updatedAt", "updated_at", "publishedAt", "published_at",
                             "lastUpdatedAt", "last_updated_at", "dataUpdatedAt", "data_updated_at"}
    source_timestamps = [value for value in recursive_values(sources, source_timestamp_keys)
                         if parse_dt(value)]
    for source in sources:
        if isinstance(source, dict):
            name = source.get("name") or source.get("provider") or source.get("source") or source.get("id")
            license_value = source.get("license") or source.get("licence") or source.get("licenseName") or source.get("license_name")
            url = source.get("url") or source.get("sourceUrl") or source.get("source_url")
            if name:
                source_names.append(str(name))
            if license_value:
                licenses.append(str(license_value))
            if url:
                source_urls.append(str(url))
        elif isinstance(source, str):
            source_names.append(source)
    access = meta.get("access") if isinstance(meta.get("access"), dict) else {}
    return {
        "request_id": meta.get("requestId") or meta.get("request_id"),
        "generated_at_utc": generated_at,
        "access_plan": access.get("plan"),
        "source_names": sorted(set(source_names)),
        "source_licenses": sorted(set(licenses)),
        "source_urls": sorted(set(source_urls)),
        "source_record_timestamps_utc": sorted(set(source_timestamps)),
        "source_record_timestamp_present": bool(source_timestamps),
        "source_metadata_present": bool(sources),
    }


def request_json(path, api_key, timeout=25):
    headers = {
        "Accept": "application/json",
        "User-Agent": "V64-Phase1-OpenFootAPI-Acceptance/1.0",
    }
    if api_key:
        headers["Authorization"] = "Bearer " + api_key
    request = Request(BASE + path, headers=headers)
    captured = utcnow()
    try:
        with urlopen(request, timeout=timeout) as response:
            raw = response.read()
            status = response.status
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
        result.update(extract_meta(payload))
        error = payload.get("error")
        if isinstance(error, dict):
            result["error_code"] = error.get("code") or error.get("error_code")
        data = payload.get("data")
        if isinstance(data, (list, dict)):
            result["data_count"] = len(data) if isinstance(data, list) else 1
    else:
        result["error_type"] = "INVALID_JSON_OR_ENVELOPE"
    return result, payload


def list_data(payload):
    data = payload.get("data") if isinstance(payload, dict) else None
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        for key in ("matches", "competitions", "items", "results"):
            if isinstance(data.get(key), list):
                return data[key]
        return [data]
    return []


def match_status(match):
    return str(match.get("status") or match.get("matchStatus") or "").casefold()


def match_id(match):
    return match.get("id") or match.get("matchId") or match.get("match_id")


def xg_shape(payload):
    data = payload.get("data") if isinstance(payload, dict) else None
    if not isinstance(data, dict):
        return {"shot_rows": None, "shots_with_xg": None, "xg_complete": False}
    shots = data.get("shots")
    if not isinstance(shots, list):
        shots = []
        periods = data.get("periods")
        for period in periods if isinstance(periods, list) else []:
            if isinstance(period, dict) and isinstance(period.get("shots"), list):
                shots.extend(period["shots"])
    if not shots:
        return {"shot_rows": len(shots), "shots_with_xg": 0, "xg_complete": False}
    valid = 0
    for shot in shots:
        if not isinstance(shot, dict):
            continue
        value = next((shot[key] for key in ("xg", "expectedGoals", "expected_goals") if key in shot), None)
        try:
            number = float(value)
            if 0 <= number <= 1:
                valid += 1
        except (TypeError, ValueError):
            pass
    return {"shot_rows": len(shots), "shots_with_xg": valid, "xg_complete": valid == len(shots)}


def lineup_shape(payload):
    data = payload.get("data") if isinstance(payload, dict) else None
    if not isinstance(data, dict):
        return "UNKNOWN"
    sides = []
    for side in ("home", "away"):
        item = data.get(side)
        if not isinstance(item, dict):
            return "UNKNOWN"
        kind = str(item.get("lineup_type") or item.get("type") or "").casefold()
        if item.get("confirmed") is True or kind in {"confirmed", "official"}:
            sides.append("CONFIRMED")
        elif item.get("confirmed") is False or kind in {"predicted", "probable"}:
            sides.append("PREDICTED")
        else:
            sides.append("UNKNOWN")
    if sides == ["CONFIRMED", "CONFIRMED"]:
        return "CONFIRMED"
    return "PREDICTED" if "PREDICTED" in sides else "UNKNOWN"


def run_probe(api_key, season, sample_per_league=3, delay=0.15):
    report = {
        "schema": "openfootapi-phase1-acceptance-v1",
        "provider": "OpenFootAPI",
        "access_mode": "authenticated_api_key",
        "started_at_utc": utcnow(),
        "season": season,
        "raw_payloads_persisted": False,
        "upstream_licence_must_be_checked_per_response": True,
        "access_mode": ("public_demo_key_starter" if api_key == "of_demo_openfootapi_docs"
                        else "account_api_key" if api_key else "NO_AUTH_CONFIGURED"),
        "by_league": {},
        "request_count": 0,
    }

    def call(path):
        report["request_count"] += 1
        result, payload = request_json(path, api_key)
        time.sleep(delay)
        return result, payload

    catalog_result, catalog_payload = call("/v1/competitions")
    report["competitions_endpoint"] = catalog_result
    catalog = list_data(catalog_payload)
    catalog_index = {str(item.get("id")): item for item in catalog
                     if isinstance(item, dict) and item.get("id")}

    for league, competition_id in LEAGUES.items():
        item = {
            "competition_id": competition_id,
            "competition_found": competition_id in catalog_index,
            "fixture_endpoint": None,
            "finished_matches_seen": 0,
            "sampled_matches": 0,
            "xg": [],
            "lineups": [],
            "events": [],
            "match_records": [],
            "licence_status": "UNKNOWN",
        }
        competition = catalog_index.get(competition_id)
        if competition:
            license_values = recursive_values(
                competition, {"license", "licence", "licenseName", "license_name"})
            source_values = recursive_values(competition, {"source", "sources", "provider"})
            item["competition_license_values"] = sorted(set(str(v) for v in license_values))[:10]
            item["competition_source_values"] = sorted(set(str(v) for v in source_values))[:10]
            item["licence_status"] = "METADATA_PRESENT" if license_values else "MISSING"

        query = urlencode({"competition": competition_id, "season": season})
        fixture_result, fixture_payload = call("/v1/matches?" + query)
        item["fixture_endpoint"] = fixture_result
        matches = [match for match in list_data(fixture_payload) if isinstance(match, dict)]
        finished = [match for match in matches
                    if match_status(match) in {"finished", "ft", "completed"} and match_id(match)]
        finished.sort(key=lambda match: str(
            match.get("kickoffAt") or match.get("kickoff_utc") or ""), reverse=True)
        chosen = finished[:max(0, sample_per_league)]
        item["finished_matches_seen"] = len(finished)
        item["sampled_matches"] = len(chosen)

        for match in chosen:
            provider_match_id = str(match_id(match))
            match_record = {
                "match_id_sha256": hashlib.sha256(provider_match_id.encode()).hexdigest(),
                "kickoff_at": match.get("kickoffAt") or match.get("kickoff_utc"),
                "endpoints": {},
            }
            for endpoint in ("xg", "lineups", "events"):
                result, payload = call(f"/v1/matches/{provider_match_id}/{endpoint}")
                fields = ("http_status", "error_code", "captured_at_utc", "generated_at_utc",
                          "sha256", "source_names", "source_licenses",
                          "source_metadata_present", "access_plan")
                summary = {key: result.get(key) for key in fields}
                if endpoint == "xg" and result.get("http_status") == 200:
                    summary.update(xg_shape(payload))
                elif endpoint == "lineups" and result.get("http_status") == 200:
                    summary["lineup_status"] = lineup_shape(payload)
                match_record["endpoints"][endpoint] = summary
                item[endpoint].append(summary)
            item["match_records"].append(match_record)
            report["by_league"].setdefault(league, item)
        report["by_league"][league] = item

    report["finished_at_utc"] = utcnow()
    return report


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--season", default="2026/27")
    parser.add_argument("--sample-per-league", type=int, default=3)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    api_key = os.environ.get("OPENFOOTAPI_API_KEY", "").strip() or "of_demo_openfootapi_docs"
    if not 1 <= args.sample_per_league <= 10:
        print("sample-per-league must be 1..10", file=sys.stderr)
        return 2
    report = run_probe(api_key, args.season, args.sample_per_league, delay=2.1)
    output = Path(args.out)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
