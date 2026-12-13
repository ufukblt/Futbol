"""Per-league/provider/field coverage; verified pre-kickoff rows count as verified."""
from collections import defaultdict
import math
from datetime import datetime,timezone
from v64_provider_adapters import parse_aware
VERIFIED={"VERIFIED","VERIFIED_PRE_KICKOFF"}
def build_quality_report(fixtures,observations,generated_at=None,expected_fields=None):
    generated_at=generated_at or datetime.now(timezone.utc).isoformat().replace("+00:00","Z")
    den=defaultdict(set)
    for f in fixtures:
        if f.get("league") and f.get("fixture_id"): den[f["league"]].add(f["fixture_id"])
    groups=defaultdict(list)
    for o in observations: groups[(o.get("league"),o.get("source_id"),o.get("field"))].append(o)
    if expected_fields:
        for league in den:
            for source,field in expected_fields: groups.setdefault((league,source,field),[])
    out=[]
    for (league,source,field),rows in sorted(groups.items(),key=lambda x:str(x[0])):
        n=len(den.get(league,set())) or None
        def has_value(row):
            value=row.get("value")
            if value is None: return False
            if isinstance(value,str): return value.strip().casefold() not in {"","null","none","nan","n/a","na"}
            if isinstance(value,float): return math.isfinite(value)
            return True
        present={r.get("fixture_id") for r in rows
                 if r.get("fixture_id") in den.get(league,set()) and r.get("status") in VERIFIED and has_value(r)}
        pre_present={r.get("fixture_id") for r in rows
                     if r.get("fixture_id") in den.get(league,set()) and r.get("status")=="VERIFIED_PRE_KICKOFF" and has_value(r)}
        stamps=[d for r in rows if (d:=parse_aware(r.get("collected_at")))]
        out.append({"league":league,"source_id":source,"field":field,"fixture_denominator":n,
            "verified_fixture_count":len(present),"coverage_pct":round(100*len(present)/n,2) if n else None,
            "pre_kickoff_verified_fixture_count":len(pre_present),
            "pre_kickoff_coverage_pct":round(100*len(pre_present)/n,2) if n else None,
            "latest_collected_at":max(stamps).isoformat().replace("+00:00","Z") if stamps else None,
            "unknown_count":sum(r.get("status") not in VERIFIED or not has_value(r) for r in rows),
            "duplicate_observation_rows":len(rows)-len({(r.get("fixture_id"),r.get("source_record_id")) for r in rows}),
            "status":"MEASURED" if n else "UNKNOWN_DENOMINATOR"})
    return {"schema":"v64-source-quality-report-v1","generated_at":generated_at,
            "fixture_league_counts":{k:len(v) for k,v in sorted(den.items())},"groups":out,
            "guardrail":"UNKNOWN is not zero; verified counts are fixture-level."}
