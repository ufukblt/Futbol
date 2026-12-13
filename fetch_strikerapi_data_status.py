#!/usr/bin/env python3
"""Fetch StrikerAPI data freshness once; keep the response private and hashed."""
from __future__ import annotations
import argparse,hashlib,json,os
from pathlib import Path
from strikerapi_collector import post,utc_now

def fetch(out,key):
    started=utc_now()
    payload,status,headers=post("get_data_status",{},key)
    if status!=200: raise RuntimeError(f"unexpected HTTP status {status}")
    raw=json.dumps(payload,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()
    result={"schema":"strikerapi-data-status-probe-v1","request_started_at_utc":started,
            "retrieved_at_utc":utc_now(),"http_status":status,
            "sha256":hashlib.sha256(raw).hexdigest(),
            "data":payload.get("data",payload) if isinstance(payload,dict) else payload}
    Path(out).parent.mkdir(parents=True,exist_ok=True)
    Path(out).write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
    data=result["data"] if isinstance(result["data"],dict) else {}
    datasets=data.get("datasets",[])
    print(json.dumps({"status":"FETCHED","datasets":len(datasets),
        "fresh":sum(x.get("status")=="fresh" for x in datasets if isinstance(x,dict)),
        "sha256":result["sha256"]},ensure_ascii=False))
    return result

def main():
    p=argparse.ArgumentParser();p.add_argument("--out",required=True);a=p.parse_args()
    key=os.environ.get("STRIKERAPI_API_KEY")
    if not key:p.error("STRIKERAPI_API_KEY is required")
    fetch(a.out,key)
if __name__=="__main__":main()
