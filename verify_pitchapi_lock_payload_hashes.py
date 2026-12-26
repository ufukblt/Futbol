#!/usr/bin/env python3
"""Verify original canonical hashes in a PitchAPI lock payload before private ingestion.

An empty lock list is reported as NO_LOCKS_CREATED (exit 2), never as a
successful SHA-256 verification. Existing stored hashes are never modified.
"""
from __future__ import annotations
import argparse, hashlib, json, sys
from pathlib import Path

def canonical(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")

def verify(payload_path: str):
    payload=json.loads(Path(payload_path).read_text(encoding="utf-8"))
    locks=payload.get("locks")
    if not isinstance(locks,list):
        result={"schema":"pitchapi-lock-payload-hash-audit-v1","records_checked":0,
                "passed":0,"failed":0,"decision":"INVALID_LOCK_PAYLOAD"}
        print(json.dumps(result,ensure_ascii=False))
        return 1
    if not locks:
        result={"schema":"pitchapi-lock-payload-hash-audit-v1","records_checked":0,
                "passed":0,"failed":0,"decision":"NO_LOCKS_CREATED"}
        print(json.dumps(result,ensure_ascii=False))
        return 2
    failures=[]
    for index,record in enumerate(locks):
        if not isinstance(record,dict):
            failures.append({"index":index,"reason":"RECORD_NOT_OBJECT"})
            continue
        stored=record.get("record_sha256")
        if not isinstance(stored,str) or len(stored)!=64 or any(c not in "0123456789abcdef" for c in stored):
            failures.append({"forecast_id":record.get("forecast_id"),"reason":"INVALID_STORED_HASH"})
            continue
        unhashed=dict(record)
        unhashed.pop("record_sha256",None)
        actual=hashlib.sha256(canonical(unhashed)).hexdigest()
        if actual!=stored:
            failures.append({"forecast_id":record.get("forecast_id"),"reason":"HASH_MISMATCH","actual":actual})
    result={"schema":"pitchapi-lock-payload-hash-audit-v1","records_checked":len(locks),
            "passed":len(locks)-len(failures),"failed":len(failures),"failures":failures[:50],
            "decision":"PASS" if not failures else "HOLD"}
    print(json.dumps(result,ensure_ascii=False))
    return 0 if not failures else 1

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--payload",required=True)
    a=p.parse_args()
    sys.exit(verify(a.payload))

if __name__=="__main__":
    main()
