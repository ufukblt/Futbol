#!/usr/bin/env python3
"""Validate manually researched injury/availability evidence without inventing status."""
import argparse, csv, json
from datetime import datetime, timezone
from pathlib import Path

REQUIRED={"league","team","player","status","source_url","observed_at_utc"}
ALLOWED={"injured","doubtful","suspended","available","unknown","squad_absent","likely_suspended"}

def validate(path):
    rows=[]; errors=[]
    with open(path,encoding="utf-8-sig",newline="") as f:
        reader=csv.DictReader(f)
        missing=REQUIRED-set(reader.fieldnames or [])
        if missing: raise ValueError("Missing columns: "+",".join(sorted(missing)))
        for n,row in enumerate(reader,2):
            item={k:(v.strip() if isinstance(v,str) else v) for k,v in row.items()}
            row_errors=[]
            if item["status"] not in ALLOWED: row_errors.append("invalid_status")
            if not item["source_url"].startswith(("https://","http://")): row_errors.append("invalid_source_url")
            try:
                dt=datetime.fromisoformat(item["observed_at_utc"].replace("Z","+00:00"))
                if dt.tzinfo is None: row_errors.append("timestamp_missing_timezone")
            except Exception: row_errors.append("invalid_observed_at_utc")
            if not item["league"] or not item["team"] or not item["player"]: row_errors.append("missing_identity")
            if item["status"]=="squad_absent" and item.get("medical_reason",""): row_errors.append("squad_absence_not_medical_diagnosis")
            rows.append({"row":n,"record":item,"valid":not row_errors,"errors":row_errors})
            if row_errors: errors.append({"row":n,"errors":row_errors})
    return {"schema":"manual-availability-evidence-v1","created_at_utc":datetime.now(timezone.utc).isoformat(),
            "input":str(path),"row_count":len(rows),"valid_count":len(rows)-len(errors),"error_count":len(errors),
            "records":rows,"errors":errors,
            "rules":["A squad absence is not an injury diagnosis.","A missing player is unknown, not available.","Each status must have a URL and timezone-aware observation timestamp."]}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("csv")
    p.add_argument("--out",default="availability_evidence_validated.json")
    a=p.parse_args()
    result=validate(a.csv)
    Path(a.out).write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({"rows":result["row_count"],"valid":result["valid_count"],"errors":result["error_count"],"output":a.out}))
    if result["error_count"]: raise SystemExit(2)
if __name__=="__main__": main()
