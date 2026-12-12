#!/usr/bin/env python3
"""Collect public-domain OpenFootball 2026/27 fixture/results mirrors.
Independent cross-check only: never overwrites Open-Matchday or canonical history.
"""
from __future__ import annotations
import hashlib,json
from datetime import datetime,timezone
from pathlib import Path
from urllib.request import Request,urlopen

ROOT=Path(__file__).resolve().parent
OUT=ROOT/"openfootball_snapshots"
BASE="https://raw.githubusercontent.com/openfootball/football.json/master/2026-27"
LEAGUES={
 "Premier League":"en.1.json",
 "La Liga":"es.1.json",
 "Bundesliga":"de.1.json",
 "Serie A":"it.1.json",
 "Ligue 1":"fr.1.json",
}
def fetch(url):
 req=Request(url,headers={"User-Agent":"FutbolModel-OpenFootball-Audit/1.0"})
 with urlopen(req,timeout=30) as res:
  if res.status!=200: raise RuntimeError(f"HTTP {res.status}")
  return res.read()

def extract_full_time_score(match):
 """Return a validated FT score pair; unknown score shapes remain missing."""
 score_obj=match.get("score")
 if not isinstance(score_obj,dict):
  return None
 ft=score_obj.get("ft")
 if (not isinstance(ft,list) or len(ft)!=2
     or any(isinstance(x,bool) or not isinstance(x,int) or x<0 for x in ft)):
  return None
 return [ft[0],ft[1]]
def main():
 now=datetime.now(timezone.utc); stamp=now.strftime("%Y%m%dT%H%M%SZ")
 folder=OUT/stamp; folder.mkdir(parents=True,exist_ok=False)
 records=[]; normalized=[]
 for league,filename in LEAGUES.items():
  url=f"{BASE}/{filename}"
  item={"league":league,"url":url,"retrieved_at_utc":now.isoformat(),"status":"UNAVAILABLE"}
  try:
   raw=fetch(url); data=json.loads(raw.decode("utf-8"))
   matches=data.get("matches")
   if not isinstance(matches,list): raise ValueError("matches array missing")
   (folder/filename).write_bytes(raw)
   digest=hashlib.sha256(raw).hexdigest()
   done=0
   for m in matches:
    score=extract_full_time_score(m)
    if score is not None:
     done+=1
    normalized.append({"source":"OpenFootball","league":league,"date":m.get("date"),
      "home":m.get("team1"),"away":m.get("team2"),
      "home_goals":score[0] if score is not None else None,
      "away_goals":score[1] if score is not None else None,
      "round":m.get("round"),"kickoff_time":m.get("time"),
      "retrieved_at_utc":now.isoformat(),"source_file_sha256":digest})
   item.update({"status":"FETCHED","file":filename,"rows":len(matches),
      "completed":done,"bytes":len(raw),"sha256":digest})
  except Exception as exc:
   item["error"]=f"{type(exc).__name__}: {exc}"[:400]
  records.append(item)
 manifest={"schema":"openfootball-public-domain-snapshot-v1","created_at_utc":now.isoformat(),
  "source":"openfootball/football.json","source_license":"Public domain / CC0 as stated by upstream",
  "season":"2026/27","counts":{"expected":5,"fetched":sum(x["status"]=="FETCHED" for x in records),
   "unavailable":sum(x["status"]!="FETCHED" for x in records),
   "fixtures":sum(x.get("rows",0) for x in records),
   "completed":sum(x.get("completed",0) for x in records)},
  "records":records,"matches":normalized,
  "policy":"Independent fixture/result cross-check only. Never overwrite canonical results; exact team/date/score reconciliation required. No xG, lineups, injuries, odds or match stats are inferred."}
 (folder/"manifest.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding="utf-8")
 OUT.mkdir(exist_ok=True)
 (OUT/"latest.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding="utf-8")
 print(json.dumps(manifest["counts"],ensure_ascii=False))
 return 0 if manifest["counts"]["fetched"]==5 else 2
if __name__=="__main__": raise SystemExit(main())
