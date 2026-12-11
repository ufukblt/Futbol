#!/usr/bin/env python3
"""Measure Open-Matchday stat-field availability without imputing values."""
from __future__ import annotations
import csv,json
from datetime import datetime,timezone
from pathlib import Path

ROOT=Path(__file__).resolve().parent
MANIFEST=ROOT/"data_snapshots"/"latest.json"
OUT=ROOT/"stats_coverage_reports"
FIELDS=("ht_home","ht_away","home_shots","away_shots","home_target","away_target",
 "home_fouls","away_fouls","home_corners","away_corners","home_yellow","away_yellow",
 "home_red","away_red","home_corners_1h","away_corners_1h","home_corners_2h","away_corners_2h",
 "goal_minutes")
def audit_rows(rows):
 rows=list(rows); result={"rows":len(rows),"fields":{}}
 for field in FIELDS:
  present=sum(1 for r in rows if str(r.get(field,"")).strip()!="")
  result["fields"][field]={"present":present,"missing":len(rows)-present,
   "coverage_pct":round(100*present/len(rows),2) if rows else None}
 return result
def main():
 now=datetime.now(timezone.utc)
 if not MANIFEST.exists(): raise SystemExit("BLOCKED: data_snapshots/latest.json missing")
 manifest=json.loads(MANIFEST.read_text(encoding="utf-8"))
 leagues={}
 for rec in manifest.get("records",[]):
  if rec.get("dataset")!="results" or rec.get("status")!="FETCHED": continue
  path=ROOT/"data_snapshots"/rec["snapshot_dir"]/rec["file"]
  if not path.exists(): continue
  with path.open(encoding="utf-8-sig",newline="") as f:
   leagues[rec["league"]]=audit_rows(csv.DictReader(f))
 report={"schema":"open-matchday-stat-coverage-v1","created_at_utc":now.isoformat(),
  "source_snapshot_utc":manifest.get("created_at_utc"),"leagues":leagues,
  "policy":"Availability only. A populated source cell is not independent validation. Blank remains missing; no imputation. Match-level source and canonical reconciliation is still required."}
 OUT.mkdir(exist_ok=True)
 (OUT/"latest.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
 stamp=now.strftime("%Y%m%dT%H%M%SZ")
 (OUT/f"{stamp}.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
 print(json.dumps({k:v["rows"] for k,v in leagues.items()},ensure_ascii=False))
 return 0 if leagues else 2
if __name__=="__main__": raise SystemExit(main())
