"""V64 field-level source quality report; unknown denominators stay unknown."""
from __future__ import annotations
from collections import defaultdict
from datetime import datetime, timezone
from typing import Any
from v64_provider_adapters import parse_aware

def build_quality_report(fixtures: list[dict[str, Any]], observations: list[dict[str, Any]],
                         generated_at: str | None = None) -> dict[str, Any]:
    generated_at = generated_at or datetime.now(timezone.utc).isoformat().replace("+00:00","Z")
    denominators=defaultdict(set)
    for f in fixtures:
        if f.get("league") and f.get("fixture_id"):
            denominators[f["league"]].add(f["fixture_id"])
    grouped=defaultdict(list)
    for o in observations:
        grouped[(o.get("league"),o.get("source_id"),o.get("field"))].append(o)
    report=[]
    for (league,source,field), rows in sorted(grouped.items(),key=lambda x:str(x[0])):
        expected=denominators.get(league,set())
        present={r.get("fixture_id") for r in rows if r.get("fixture_id") and r.get("status")=="VERIFIED"}
        denominator=len(expected) if expected else None
        latest=[]
        for r in rows:
            dt=parse_aware(r.get("event_time") or r.get("collected_at"))
            if dt: latest.append(dt)
        report.append({"league":league,"source_id":source,"field":field,
                       "fixture_denominator":denominator,"verified_fixture_count":len(present),
                       "coverage_pct":round(100*len(present)/denominator,2) if denominator else None,
                       "latest_observed_at":max(latest).isoformat().replace("+00:00","Z") if latest else None,
                       "unknown_count":sum(r.get("status")!="VERIFIED" for r in rows),
                       "duplicate_observation_rows":len(rows)-len({(r.get("fixture_id"),r.get("source_record_id")) for r in rows}),
                       "status":"MEASURED" if denominator is not None else "UNKNOWN_DENOMINATOR"})
    return {"schema":"v64-source-quality-report-v1","generated_at":generated_at,
            "fixture_league_counts":{k:len(v) for k,v in sorted(denominators.items())},
            "groups":report,
            "guardrail":"No value is imputed. UNKNOWN is not zero. A verified count is fixture-level, not raw-row-level."}
