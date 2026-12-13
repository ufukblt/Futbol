#!/usr/bin/env python3
"""Emit a sanitized per-league result completeness report from normalized snapshots."""
import argparse
import csv
import json
from datetime import datetime, timezone
from pathlib import Path

from team_match_history import build_normalized_result_rows, assess_league_result_freshness


def read_csv(path):
    with Path(path).open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def audit_result_completeness(fixtures_path, observations_path, alias_registry_path,
                              cutoff_utc=None, max_result_age_hours=72,
                              overdue_grace_hours=6, open_manifest_path=None):
    cutoff_utc = cutoff_utc or datetime.now(timezone.utc).isoformat()
    fixtures = read_csv(fixtures_path)
    observations = read_csv(observations_path)
    aliases = json.loads(Path(alias_registry_path).read_text(encoding="utf-8"))
    history, unresolved_aliases = build_normalized_result_rows(
        fixtures, observations, aliases, cutoff_utc
    )
    by_league = assess_league_result_freshness(
        fixtures, history, cutoff_utc,
        max_latest_result_age_hours=max_result_age_hours,
        overdue_grace_hours=overdue_grace_hours,
        unresolved_lookback_hours=72,
    )
    upstream = {"freshness_status":"UNKNOWN","generated_at_utc":None,"age_hours":None,"sha256":None}
    if open_manifest_path:
        manifest=json.loads(Path(open_manifest_path).read_text(encoding="utf-8"))
        upstream=manifest.get("upstream_build_summary") or upstream
        summary_sha=str(upstream.get("sha256","")).lower()
        relevant=[r for r in manifest.get("records",[]) if r.get("dataset") in {"fixtures","results"}]
        datasets={r.get("dataset") for r in relevant}
        hash_ok=(len(summary_sha)==64 and all(c in "0123456789abcdef" for c in summary_sha)
                 and {"fixtures","results"}.issubset(datasets)
                 and all(str(r.get("upstream_build_summary_sha256","")).lower()==summary_sha for r in relevant))
        if not hash_ok:
            upstream["freshness_status"]="HASH_MISMATCH_OR_MISSING"
        stamp=upstream.get("generated_at_utc")
        if stamp:
            from datetime import datetime
            parsed=datetime.fromisoformat(str(stamp).replace("Z","+00:00"))
            cutoff_dt=datetime.fromisoformat(str(cutoff_utc).replace("Z","+00:00"))
            if parsed.tzinfo is None or cutoff_dt.tzinfo is None:
                upstream["freshness_status"]="INVALID_TIMESTAMP"
            else:
                age=(cutoff_dt.astimezone(timezone.utc)-parsed.astimezone(timezone.utc)).total_seconds()/3600
                upstream["age_hours"]=round(age,2)
                if age < -5/60 or age > 72:
                    upstream["freshness_status"]="STALE_OR_FUTURE"
    upstream_ok=upstream.get("freshness_status")=="FRESH"
    # Also require the build-summary latest result date to agree with normalized observations.
    for league,status in by_league.items():
        record=next((r for r in manifest.get("records",[]) if r.get("dataset")=="results" and r.get("league")==league),None) if open_manifest_path else None
        expected=record.get("upstream_latest_result_date") if record else None
        if not record or expected != status.get("latest_result_date"):
            status["eligible"]=False
            status["status"]="INELIGIBLE"
            status.setdefault("reasons",[]).append("UPSTREAM_LATEST_RESULT_DATE_MISMATCH")
    return {
        "schema": "v64-league-result-completeness-v1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "prediction_cutoff_utc": cutoff_utc,
        "fixture_rows": len(fixtures),
        "observation_rows": len(observations),
        "verified_completed_result_rows": len(history),
        "unresolved_team_alias_count": len(unresolved_aliases),
        "upstream_build_summary": upstream,
        "overall_status": "FRESH" if upstream_ok and by_league and all(x["eligible"] for x in by_league.values()) else "BLOCKED",
        "by_league": by_league,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--fixtures", required=True)
    parser.add_argument("--observations", required=True)
    parser.add_argument("--alias-registry", default="team_alias_registry_v64.json")
    parser.add_argument("--open-manifest", required=True)
    parser.add_argument("--cutoff-utc")
    parser.add_argument("--max-result-age-hours", type=float, default=72)
    parser.add_argument("--overdue-grace-hours", type=float, default=6)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    result = audit_result_completeness(
        args.fixtures, args.observations, args.alias_registry,
        args.cutoff_utc, args.max_result_age_hours, args.overdue_grace_hours, args.open_manifest
    )
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({
        "overall_status": result["overall_status"],
        "upstream_build_summary": result["upstream_build_summary"],
        "verified_completed_result_rows": result["verified_completed_result_rows"],
        "by_league": {
            league: {
                "status": value["status"],
                "latest_result_date": value["latest_result_date"],
                "latest_result_age_hours": value["latest_result_age_hours"],
                "overdue_unresolved_fixture_count": value["overdue_unresolved_fixture_count"],
                "reasons": value["reasons"],
            } for league, value in result["by_league"].items()
        }
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
