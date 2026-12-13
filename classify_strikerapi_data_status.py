#!/usr/bin/env python3
"""Classify StrikerAPI dataset freshness and write valid GitHub Actions outputs."""
from __future__ import annotations
import argparse,json
from pathlib import Path

def classify(payload):
    data=payload.get("data",payload) if isinstance(payload,dict) else {}
    if isinstance(data,dict) and isinstance(data.get("data"),dict) and "datasets" not in data:
        data=data["data"]
    datasets=data.get("datasets",[]) if isinstance(data,dict) else []
    by={x.get("dataset"):x for x in datasets if isinstance(x,dict)}
    result={}
    for key in ("games","plays","events","odds"):
        result[f"{key}_fresh"]=by.get(key,{}).get("status")=="fresh"
    event_items=[by[key] for key in ("plays","events") if key in by]
    result["events_fresh"]=bool(event_items) and all(item.get("status")=="fresh" for item in event_items)
    return result

def write_github_outputs(values,path):
    lines=[f"{key}={'true' if value else 'false'}" for key,value in values.items()]
    with Path(path).open("a",encoding="utf-8",newline="") as f:
        f.write("\n".join(lines)+"\n")

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--input",required=True)
    p.add_argument("--output",required=True)
    a=p.parse_args()
    payload=json.loads(Path(a.input).read_text(encoding="utf-8"))
    values=classify(payload)
    write_github_outputs(values,a.output)
    print(json.dumps(values,ensure_ascii=False,sort_keys=True))
if __name__=="__main__":main()
