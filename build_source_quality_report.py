#!/usr/bin/env python3
"""Build a conservative field/source coverage report from normalized CSV inputs.

This tool does not join team names, infer missing values, or alter forecasts.
Input fixtures: match_key,league,kickoff_utc,home_team,away_team
Input observations: match_key,source,field,value,observed_at_utc
Optional observation columns: evidence_status,source_event_id,source_url,snapshot_sha256
"""
from __future__ import annotations
import argparse, csv, json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

FIXTURE_REQUIRED = {"match_key", "league", "kickoff_utc", "home_team", "away_team"}
OBS_REQUIRED = {"match_key", "source", "field", "value", "observed_at_utc"}
EXPECTED_REQUIRED = {"league", "source", "field"}
FRESHNESS_HOURS = {
    "fixture": 24, "kickoff": 24, "xg": 168, "xga": 168,
    "lineup": 36, "probable_lineup": 36, "confirmed_lineup": 12,
    "injury": 48, "availability": 48, "odds": 24, "odds_movement": 6,
    "shots": 168, "shots_on_target": 168, "big_chances": 168,
    "home_shots": 168, "away_shots": 168, "home_shots_on_target": 168, "away_shots_on_target": 168,
    "home_fouls": 168, "away_fouls": 168, "home_corners": 168, "away_corners": 168,
    "home_goals": 168, "away_goals": 168, "home_yellow_cards": 168, "away_yellow_cards": 168,
    "home_red_cards": 168, "away_red_cards": 168,
}

def parse_utc(value: str):
    if not value:
        return None
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if dt.tzinfo is None:
        return None
    return dt.astimezone(timezone.utc)

def read_csv(path: str, required: set[str]):
    with open(path, encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        fields = set(reader.fieldnames or [])
        missing = sorted(required - fields)
        if missing:
            raise ValueError(f"{path}: missing required columns: {','.join(missing)}")
        return list(reader)

def build_report(fixtures, observations, now=None, expected=None):
    now = now or datetime.now(timezone.utc)
    fixture_map = {}
    for row in fixtures:
        key = (row.get("match_key") or "").strip()
        if not key:
            raise ValueError("fixture row has blank match_key")
        if key in fixture_map:
            raise ValueError(f"duplicate fixture match_key: {key}")
        if not all((row.get(k) or "").strip() for k in ("league", "kickoff_utc", "home_team", "away_team")):
            raise ValueError(f"fixture {key}: league, kickoff_utc, home_team and away_team are required")
        fixture_map[key] = row

    groups = defaultdict(list)
    orphan_count = 0
    invalid_time_count = 0
    for row in observations:
        key = (row.get("match_key") or "").strip()
        if key not in fixture_map:
            orphan_count += 1
            continue
        source = (row.get("source") or "").strip()
        field = (row.get("field") or "").strip().casefold()
        if not source or not field:
            raise ValueError("observation rows require nonblank source and field")
        observed = parse_utc((row.get("observed_at_utc") or "").strip())
        if observed is None:
            invalid_time_count += 1
        value = (row.get("value") or "").strip()
        status = (row.get("evidence_status") or "").strip().upper()
        groups[(fixture_map[key]["league"], source, field)].append({
            "match_key": key, "value_present": bool(value), "observed": observed,
            "evidence_status": status, "source_event_id": (row.get("source_event_id") or "").strip(),
        })

    expected_keys = set()
    for item in (expected or []):
        league = (item.get("league") or "").strip()
        source = (item.get("source") or "").strip()
        field = (item.get("field") or "").strip().casefold()
        if not league or not source or not field:
            raise ValueError("expected matrix rows require nonblank league, source and field")
        expected_keys.add((league, source, field))
    report_groups = []
    expected_scope = {(x["league"].strip(),x["source"].strip(),x["field"].strip().casefold()):(x.get("scope_column") or "").strip() for x in (expected or [])}
    expected_storage_scope = {(x["league"].strip(),x["source"].strip(),x["field"].strip().casefold()):(x.get("storage_scope") or "normalized_csv").strip() for x in (expected or [])}
    for (league, source, field) in sorted(set(groups) | expected_keys):
        rows = groups.get((league, source, field), [])
        scope_column = expected_scope.get((league,source,field), "")
        storage_scope = expected_storage_scope.get((league,source,field), "normalized_csv")
        if not rows and storage_scope != "normalized_csv":
            scope_status = {
                "private_supabase": "SEPARATE_PRIVATE_STORE",
                "disabled": "DISABLED_OPTIONAL_SOURCE",
                "manual_missing": "MANUAL_SOURCE_MISSING",
            }.get(storage_scope, "OUT_OF_CSV_SCOPE")
            report_groups.append({
                "league": league, "source": source, "field": field,
                "storage_scope": storage_scope,
                "scope_status": scope_status,
                "fixture_count": None,
                "total_league_fixture_count": sum(1 for f in fixtures if f["league"] == league),
                "denominator_scope_column": scope_column or None,
                "matches_with_observation": None,
                "matches_with_value": None,
                "coverage_pct": None,
                "duplicate_match_rows": None,
                "presence_conflict_matches": None,
                "latest_observed_at_utc": None,
                "latest_age_hours": None,
                "freshness_limit_hours": FRESHNESS_HOURS.get(field),
                "freshness_status": scope_status,
            })
            continue
        scoped_fixtures = [f for f in fixtures if f["league"] == league and (not scope_column or str(f.get(scope_column,"")).strip().casefold() in {"true","1","yes"})]
        denominator = len(scoped_fixtures) if scope_column else sum(1 for f in fixtures if f["league"] == league)
        by_match = defaultdict(list)
        for row in rows:
            by_match[row["match_key"]].append(row)
        present = {k for k, vals in by_match.items() if any(v["value_present"] for v in vals)}
        duplicate_matches = {k for k, vals in by_match.items() if len(vals) > 1}
        conflict_matches = set()
        for key, vals in by_match.items():
            values = {v["value_present"] for v in vals}
            if len(values) > 1:
                conflict_matches.add(key)
        timestamps = [r["observed"] for r in rows if r["observed"] is not None]
        latest = max(timestamps) if timestamps else None
        age_hours = round((now - latest).total_seconds() / 3600, 2) if latest else None
        limit = FRESHNESS_HOURS.get(field)
        stale = age_hours is not None and limit is not None and age_hours > limit
        report_groups.append({
            "league": league, "source": source, "field": field,
            "storage_scope": storage_scope,
            "scope_status": "IN_NORMALIZED_CSV",
            "fixture_count": denominator,
            "total_league_fixture_count": sum(1 for f in fixtures if f["league"] == league),
            "denominator_scope_column": scope_column or None,
            "matches_with_observation": len(by_match),
            "matches_with_value": len(present),
            "coverage_pct": round(100 * len(present) / max(1, denominator), 2),
            "duplicate_match_rows": len(duplicate_matches),
            "presence_conflict_matches": len(conflict_matches),
            "latest_observed_at_utc": latest.isoformat().replace("+00:00", "Z") if latest else None,
            "latest_age_hours": age_hours,
            "freshness_limit_hours": limit,
            "freshness_status": "STALE" if stale else ("UNKNOWN" if age_hours is None or limit is None else "FRESH"),
        })

    leagues = sorted({r["league"] for r in fixtures})
    summary = {}
    for league in leagues:
        total = sum(1 for r in fixtures if r["league"] == league)
        summary[league] = {"fixtures": total}
    return {
        "schema": "normalized-source-quality-report-v1",
        "generated_at_utc": now.isoformat().replace("+00:00", "Z"),
        "fixture_count": len(fixtures),
        "league_summary": summary,
        "observation_rows": len(observations),
        "orphan_observation_rows": orphan_count,
        "invalid_or_missing_observation_timestamps": invalid_time_count,
        "freshness_policy_hours": FRESHNESS_HOURS,
        "groups": report_groups,
        "limitations": [
            "No fuzzy matching, team-name aliasing or cross-source ID inference is performed.",
            "A blank value is missing, not zero; this report does not impute values.",
            "Presence coverage does not certify correctness, provider rights, or model eligibility.",
            "Duplicate observations are flagged, not silently deduplicated.",
            "Unknown freshness thresholds remain UNKNOWN rather than being called fresh.",
            "Only fields and matches present in the supplied normalized CSV files are measured."
        ]
    }

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--fixtures", required=True, help="CSV with match_key,league,kickoff_utc,home_team,away_team")
    p.add_argument("--observations", required=True, help="Long CSV with match_key,source,field,value,observed_at_utc")
    p.add_argument("--expected", help="Optional CSV with league,source,field to report zero-coverage combinations")
    p.add_argument("--out", default="source_quality_report.json")
    a = p.parse_args()
    fixtures = read_csv(a.fixtures, FIXTURE_REQUIRED)
    observations = read_csv(a.observations, OBS_REQUIRED)
    expected = read_csv(a.expected, EXPECTED_REQUIRED) if a.expected else []
    report = build_report(fixtures, observations, expected=expected)
    Path(a.out).write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({
        "fixture_count": report["fixture_count"],
        "observation_rows": report["observation_rows"],
        "orphan_observation_rows": report["orphan_observation_rows"],
        "groups": len(report["groups"]),
        "report": a.out
    }, ensure_ascii=False))

if __name__ == "__main__":
    main()
