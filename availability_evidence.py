#!/usr/bin/env python3
"""Validate timestamped team-availability evidence without inferring absences."""
from __future__ import annotations
import argparse, hashlib, json
from datetime import datetime, timezone
from pathlib import Path

ALLOWED_TYPES={"injury","suspension","availability","lineup"}
ALLOWED_STATUS={
 "injury":{"confirmed_out","doubtful","available","unknown"},
 "suspension":{"suspended","eligible","unknown"},
 "availability":{"confirmed_out","doubtful","available","not_in_squad","unknown"},
 "lineup":{"confirmed_starter","confirmed_bench","predicted_starter","predicted_bench","not_in_squad","unknown"},
}
ALLOWED_SOURCES={"official_club","official_league","verified_provider","manual_verified"}
REQUIRED=("league","team","subject","evidence_type","status","source_type","source_url",
          "published_at_utc","captured_at_utc","valid_for_kickoff_utc")

def parse_utc(value):
    if not isinstance(value,str) or not value:
        raise ValueError("timestamp must be a non-empty ISO-8601 string")
    dt=datetime.fromisoformat(value.replace("Z","+00:00"))
    if dt.tzinfo is None: raise ValueError("timestamp must include timezone")
    return dt.astimezone(timezone.utc)

def validate_record(row):
    if not isinstance(row,dict): raise ValueError("record must be an object")
    for key in REQUIRED:
        if not row.get(key): raise ValueError(f"missing required field: {key}")
    kind=row["evidence_type"]; status=row["status"]; source=row["source_type"]
    if kind not in ALLOWED_TYPES: raise ValueError("unsupported evidence_type")
    if status not in ALLOWED_STATUS[kind]: raise ValueError("status is not valid for evidence_type")
    if source not in ALLOWED_SOURCES: raise ValueError("unsupported source_type")
    url=row["source_url"]
    if not (url.startswith("https://") and len(url)<=2048): raise ValueError("source_url must be HTTPS")
    published=parse_utc(row["published_at_utc"])
    captured=parse_utc(row["captured_at_utc"])
    kickoff=parse_utc(row["valid_for_kickoff_utc"])
    if published>captured: raise ValueError("published_at_utc cannot be after captured_at_utc")
    if captured>kickoff: raise ValueError("evidence captured after kickoff cannot inform pre-match prediction")
    clean={k:row.get(k) for k in REQUIRED}
    clean["notes"]=str(row.get("notes",""))
    clean["evidence_id"]=hashlib.sha256(json.dumps(clean,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()).hexdigest()
    clean["evidence_quality"]="SOURCE_BACKED_NOT_MEDICAL_DIAGNOSIS"
    return clean

def validate_file(source,destination):
    rows=[]; seen=set(); errors=[]
    for line_no,line in enumerate(Path(source).read_text(encoding="utf-8").splitlines(),1):
        if not line.strip(): continue
        try:
            row=validate_record(json.loads(line))
            if row["evidence_id"] in seen: raise ValueError("duplicate evidence record")
            seen.add(row["evidence_id"]); rows.append(row)
        except Exception as exc:
            errors.append({"line":line_no,"error":str(exc)})
    report={"schema":"availability-evidence-validation-v1","records_valid":len(rows),
            "records_rejected":len(errors),"records":rows,"errors":errors,
            "model_ingestion_enabled":False,
            "note":"Evidence is source-backed context only; it does not diagnose injury or infer absence from missing information."}
    Path(destination).parent.mkdir(parents=True,exist_ok=True)
    Path(destination).write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({"records_valid":len(rows),"records_rejected":len(errors),"model_ingestion_enabled":False}))
    return report

def main():
    p=argparse.ArgumentParser()
    p.add_argument("source_jsonl"); p.add_argument("--out",default="availability_evidence/validated.json")
    a=p.parse_args(); validate_file(a.source_jsonl,a.out)
if __name__=="__main__": main()
