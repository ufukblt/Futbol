#!/usr/bin/env python3
"""Append-only pre-match forecast locker and isolated post-match audit writer."""
from __future__ import annotations
import argparse, hashlib, json, re
from datetime import datetime, timezone
from pathlib import Path

ROOT=Path(__file__).resolve().parent
LOCKS=ROOT/"forecast_locks"
AUDITS=ROOT/"post_match_audits"

def utc(value):
    d=datetime.fromisoformat(value.replace("Z","+00:00"))
    if d.tzinfo is None: raise ValueError("timestamp must include timezone")
    return d.astimezone(timezone.utc)

def canonical(obj):
    return json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode("utf-8")

def validate_forecast_id(value):
    value=str(value)
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}",value):
        raise ValueError("forecast_id must be a safe 1-128 character identifier")
    return value

def lock_forecast(payload, now=None, root=LOCKS):
    now=now or datetime.now(timezone.utc)
    kickoff=utc(payload["kickoff_utc"])
    cutoff=utc(payload["input_cutoff_utc"])
    if kickoff<=now: raise ValueError("cannot lock after kickoff")
    if cutoff>now: raise ValueError("input cutoff cannot be in the future")
    if cutoff>=kickoff: raise ValueError("input cutoff must precede kickoff")
    for k in ("forecast_id","league","home","away","model_version","predictions","source_snapshot_ids"):
        if k not in payload: raise ValueError(f"missing required field: {k}")
    if not payload["predictions"]: raise ValueError("predictions cannot be empty")
    forecast_id=validate_forecast_id(payload["forecast_id"])
    root=Path(root); root.mkdir(parents=True,exist_ok=True)
    path=root/(forecast_id+".json")
    if path.exists(): raise FileExistsError("forecast ID already locked; immutable record")
    record=dict(payload)
    record["locked_at_utc"]=now.isoformat()
    record["record_sha256"]=hashlib.sha256(canonical(record)).hexdigest()
    # exclusive create protects against accidental overwrite
    with path.open("x",encoding="utf-8") as f:
        json.dump(record,f,ensure_ascii=False,indent=2)
    return record

def audit_result(forecast_id, actual, audited_at=None, root=AUDITS, lock_root=LOCKS):
    forecast_id=validate_forecast_id(forecast_id)
    lock_path=Path(lock_root)/(forecast_id+".json")
    if not lock_path.exists(): raise FileNotFoundError("locked forecast not found")
    lock=json.loads(lock_path.read_text(encoding="utf-8"))
    stored_hash=lock.get("record_sha256")
    unhashed=dict(lock); unhashed.pop("record_sha256",None)
    expected_hash=hashlib.sha256(canonical(unhashed)).hexdigest()
    if not stored_hash or stored_hash!=expected_hash:
        raise ValueError("locked forecast integrity check failed")
    if utc((audited_at or datetime.now(timezone.utc).isoformat()))<utc(lock["kickoff_utc"]):
        raise ValueError("post-match audit cannot be written before kickoff")
    root=Path(root); root.mkdir(parents=True,exist_ok=True)
    path=root/(str(forecast_id)+".json")
    if path.exists(): raise FileExistsError("audit already exists; use a separately versioned correction record")
    record={"forecast_id":forecast_id,"locked_record_sha256":lock["record_sha256"],
            "actual_result":actual,"audited_at_utc":(audited_at or datetime.now(timezone.utc).isoformat()),
            "note":"Audit only. Locked prediction is not modified."}
    record["audit_sha256"]=hashlib.sha256(canonical(record)).hexdigest()
    with path.open("x",encoding="utf-8") as f: json.dump(record,f,ensure_ascii=False,indent=2)
    return record

def main():
    p=argparse.ArgumentParser()
    sub=p.add_subparsers(dest="cmd",required=True)
    l=sub.add_parser("lock"); l.add_argument("json_file")
    a=sub.add_parser("audit"); a.add_argument("forecast_id"); a.add_argument("actual_json")
    args=p.parse_args()
    if args.cmd=="lock":
        payload=json.loads(Path(args.json_file).read_text(encoding="utf-8"))
        out=lock_forecast(payload); print(json.dumps({"forecast_id":out["forecast_id"],"sha256":out["record_sha256"]}))
    else:
        actual=json.loads(Path(args.actual_json).read_text(encoding="utf-8"))
        out=audit_result(args.forecast_id,actual); print(json.dumps({"forecast_id":out["forecast_id"],"audit_sha256":out["audit_sha256"]}))
if __name__=="__main__": main()
