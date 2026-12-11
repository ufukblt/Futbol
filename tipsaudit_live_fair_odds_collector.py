#!/usr/bin/env python3
"""Collect TipsAudit's free upcoming fair-market prices (visible attribution required)."""
from __future__ import annotations
import hashlib,json
from datetime import datetime,timezone
from pathlib import Path
from urllib.request import Request,urlopen

URL="https://tipsaudit.com/api/v1/predictions"
ROOT=Path(__file__).resolve().parent
OUT=ROOT/"tipsaudit_live_snapshots"
LEAGUES={"Premier League","La Liga","Bundesliga","Serie A","Ligue 1"}
MAX_AGE_HOURS=12

def parse_dt(s):
 return datetime.fromisoformat(str(s).replace("Z","+00:00"))
def audit(payload,now=None):
 now=now or datetime.now(timezone.utc)
 raw=payload if isinstance(payload,bytes) else json.dumps(payload,ensure_ascii=False).encode()
 data=json.loads(raw.decode("utf-8-sig")) if isinstance(payload,bytes) else payload
 rows=data.get("predictions")
 if not isinstance(rows,list): raise ValueError("predictions array missing")
 generated=parse_dt(data["generated_at"])
 age=(now-generated).total_seconds()/3600
 if age<0 or age>MAX_AGE_HOURS:
  return {"schema":"tipsaudit-live-fair-odds-v1","status":"BLOCKED_STALE_SOURCE",
   "source_generated_at":data.get("generated_at"),"retrieved_at_utc":now.isoformat(),
   "source_age_hours":round(age,2),"source_sha256":hashlib.sha256(raw).hexdigest(),
   "counts":{"source_matches":len(rows),"target_league_matches":0},
   "matches":[],"reason":"Source snapshot older than 12 hours or future-dated; no market values admitted."}
 selected=[]
 for r in rows:
  if r.get("league") not in LEAGUES: continue
  try:
   kick=parse_dt(r["kickoff_utc"]); read=parse_dt(r["fair_read_at"])
   read_age=(now-read).total_seconds()/3600
  except Exception: continue
  if kick<=now or read_age<0 or read_age>MAX_AGE_HOURS: continue
  probs=r.get("fair_probabilities") or {}; odds=r.get("fair_odds") or {}
  selected.append({"source":"TipsAudit","source_license":"Free with visible attribution",
   "attribution":"Data: TipsAudit","match_id":r.get("id"),"league":r.get("league"),
   "home":r.get("home"),"away":r.get("away"),"kickoff_utc":kick.isoformat(),
   "fair_read_at":read.isoformat(),"status":r.get("status"),
   "fair_source":r.get("fair_source"),
   "market_fair_prob_home":probs.get("home"),"market_fair_prob_draw":probs.get("draw"),
   "market_fair_prob_away":probs.get("away"),
   "market_fair_odds_home":odds.get("home"),"market_fair_odds_draw":odds.get("draw"),
   "market_fair_odds_away":odds.get("away"),"value_available":r.get("value_available"),
   "url":r.get("url")})
 return {"schema":"tipsaudit-live-fair-odds-v1","status":"OK" if selected else "NO_FRESH_TARGET_MATCHES",
  "source_url":URL,"source_license":"Free with visible attribution",
  "attribution":"Data: TipsAudit","source_generated_at":data.get("generated_at"),
  "retrieved_at_utc":now.isoformat(),"source_age_hours":round(age,2),
  "source_sha256":hashlib.sha256(raw).hexdigest(),
  "counts":{"source_matches":len(rows),"target_league_matches":len(selected)},
  "matches":selected,
  "policy":"Fair market probabilities are an independent market benchmark, not our model predictions or bookmaker opening/closing odds. Source requires visible attribution. Nulls remain null; only upcoming matches with fair_read_at no older than 12h are retained."}
def main():
 now=datetime.now(timezone.utc); stamp=now.strftime("%Y%m%dT%H%M%SZ")
 folder=OUT/stamp; folder.mkdir(parents=True,exist_ok=False)
 req=Request(URL,headers={"User-Agent":"FutbolModel-TipsAudit-FairOdds/1.0","Accept":"application/json"})
 with urlopen(req,timeout=30) as response:
  raw=response.read(); etag=response.headers.get("ETag")
 report=audit(raw,now); report["etag"]=etag
 (folder/"latest.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
 OUT.mkdir(exist_ok=True)
 (OUT/"latest.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
 print(json.dumps({"status":report["status"],**report["counts"],"source_age_hours":report["source_age_hours"]},ensure_ascii=False))
 return 0 if report["status"] in ("OK","NO_FRESH_TARGET_MATCHES") else 2
if __name__=="__main__": raise SystemExit(main())
