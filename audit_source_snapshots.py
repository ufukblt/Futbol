#!/usr/bin/env python3
"""Audit immutable raw source manifests and payload hashes; no model values are changed."""
from __future__ import annotations
import argparse, hashlib, json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

def parse_utc(value):
    if not value: return None
    try: return datetime.fromisoformat(value.replace("Z","+00:00")).astimezone(timezone.utc)
    except Exception: return None

def flatten(value,prefix=""):
    out={}
    if isinstance(value,dict):
        for k,v in value.items():
            key=f"{prefix}.{k}" if prefix else str(k)
            out.update(flatten(v,key))
    elif isinstance(value,list):
        out[prefix+".[]" if prefix else "[]"]=len(value)
        for v in value[:1]:
            out.update(flatten(v,(prefix+".[]" if prefix else "[]")))
    else:
        out[prefix]=value
    return out

def audit_manifest(path:Path, max_age_hours:float|None=None):
    data=json.loads(path.read_text(encoding="utf-8"))
    records=data.get("records",[])
    now=datetime.now(timezone.utc)
    source_counts=Counter()
    endpoint_counts=Counter()
    statuses=Counter()
    bad_hash=[]; missing_files=[]; old=[]; null_counts=Counter(); field_seen=Counter()
    for rec in records:
        source=rec.get("source","unknown"); endpoint=rec.get("endpoint") or rec.get("source_key","unknown")
        source_counts[source]+=1; endpoint_counts[endpoint]+=1
        statuses[str(rec.get("http_status","unknown"))]+=1
        p=Path(rec.get("path",""))
        if not p.is_absolute(): p=path.parent/p
        if not p.exists():
            missing_files.append(str(p)); continue
        raw=p.read_bytes()
        digest=hashlib.sha256(raw).hexdigest()
        if rec.get("sha256") and digest!=rec["sha256"]: bad_hash.append(str(p))
        try: payload=json.loads(raw)
        except Exception:
            statuses["INVALID_JSON"]+=1; continue
        flat=flatten(payload)
        for key,value in flat.items():
            field_seen[key]+=1
            if value is None: null_counts[key]+=1
        ts=parse_utc(rec.get("retrieved_at_utc") or rec.get("request_started_at_utc"))
        if max_age_hours is not None and ts and (now-ts).total_seconds()>max_age_hours*3600:
            old.append({"path":str(p),"age_hours":round((now-ts).total_seconds()/3600,2)})
    report={"schema":"source-snapshot-audit-v1","created_at_utc":now.isoformat(),
            "manifest":str(path),"manifest_schema":data.get("schema"),
            "record_count":len(records),"source_counts":dict(source_counts),
            "endpoint_counts":dict(endpoint_counts),"statuses":dict(statuses),
            "bad_hash_count":len(bad_hash),"bad_hash_files":bad_hash,
            "missing_file_count":len(missing_files),"missing_files":missing_files,
            "stale_record_count":len(old),"stale_records":old,
            "null_leaf_counts":dict(null_counts),"observed_leaf_counts":dict(field_seen),
            "source_errors":data.get("errors",[]),
            "warning":"Observed JSON field coverage is not full expected-schema coverage; absent keys are not interpreted as null or zero."}
    return report

def main():
    p=argparse.ArgumentParser()
    p.add_argument("manifests",nargs="+")
    p.add_argument("--max-age-hours",type=float,default=None)
    p.add_argument("--out",default="source_snapshot_audit.json")
    a=p.parse_args()
    reports=[audit_manifest(Path(x),a.max_age_hours) for x in a.manifests]
    combined={"schema":"source-snapshot-audit-batch-v1","created_at_utc":datetime.now(timezone.utc).isoformat(),"reports":reports}
    Path(a.out).write_text(json.dumps(combined,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({"manifests":len(reports),"records":sum(x["record_count"] for x in reports),
                      "bad_hashes":sum(x["bad_hash_count"] for x in reports),
                      "missing_files":sum(x["missing_file_count"] for x in reports),"output":a.out},ensure_ascii=False))
if __name__=="__main__": main()
