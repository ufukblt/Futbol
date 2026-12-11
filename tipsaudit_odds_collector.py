#!/usr/bin/env python3
"""Collect TipsAudit's CC-BY-4.0 timestamped public football odds ledger.
This is a selective publisher track record, NOT a complete fixture odds feed.
"""
from __future__ import annotations
import hashlib,json
from datetime import datetime,timezone
from pathlib import Path
from urllib.request import Request,urlopen

URL="https://raw.githubusercontent.com/tipsaudit/track-record-public/main/data/latest.json"
ROOT=Path(__file__).resolve().parent
OUT=ROOT/"tipsaudit_snapshots"
LEAGUES={"Premier League","La Liga","Bundesliga","Serie A","Ligue 1"}
REQUIRED=("id","logged_at_utc","kickoff_utc","league","home","away","logged_before_kickoff",
 "prediction_odds_taken","prediction_closing_odds","pin_filled_at_utc","teams_reversed_after_logging")
def fetch():
 req=Request(URL,headers={"User-Agent":"FutbolModel-TipsAudit-CCBY/1.0","Accept":"application/json"})
 with urlopen(req,timeout=40) as res:
  if res.status!=200: raise RuntimeError(f"HTTP {res.status}")
  return res.read()
def normalize(row):
 missing=[k for k in REQUIRED if k not in row]
 if missing: raise ValueError("Missing schema fields: "+",".join(missing))
 return {
  "source":"TipsAudit","source_license":"CC-BY-4.0","source_attribution":"TipsAudit (tipsaudit.com)",
  "record_id":row["id"],"logged_at_utc":row.get("logged_at_utc"),
  "kickoff_utc":row.get("kickoff_utc"),"league":row.get("league"),
  "home":row.get("home"),"away":row.get("away"),
  "logged_before_kickoff":row.get("logged_before_kickoff"),
  "prediction_odds_taken":row.get("prediction_odds_taken"),
  "prediction_closing_odds":row.get("prediction_closing_odds"),
  "pin_filled_at_utc":row.get("pin_filled_at_utc"),
  "pin_open_home":row.get("pin_open_home"),"pin_open_draw":row.get("pin_open_draw"),
  "pin_open_away":row.get("pin_open_away"),"pin_close_home":row.get("pin_close_home"),
  "pin_close_draw":row.get("pin_close_draw"),"pin_close_away":row.get("pin_close_away"),
  "fair_prob_home":row.get("fair_prob_home"),"fair_prob_draw":row.get("fair_prob_draw"),
  "fair_prob_away":row.get("fair_prob_away"),
  "market_margin_avg_pct":row.get("market_margin_avg_pct"),
  "logged_record_hash":row.get("hash"),
  "teams_reversed_after_logging":row.get("teams_reversed_after_logging"),
  "void_reason":row.get("void_reason"),
 }
def audit(payload,now=None):
 now=now or datetime.now(timezone.utc)
 raw=payload if isinstance(payload,bytes) else json.dumps(payload,ensure_ascii=False).encode()
 data=json.loads(raw.decode("utf-8-sig")) if isinstance(payload,bytes) else payload
 rows=data.get("predictions")
 if not isinstance(rows,list): raise ValueError("predictions array missing")
 filtered=[normalize(x) for x in rows if x.get("league") in LEAGUES]
 invalid=[]
 for r in filtered:
  try:
   kick=datetime.fromisoformat(r["kickoff_utc"].replace("Z","+00:00"))
   logged=datetime.fromisoformat(r["logged_at_utc"].replace("Z","+00:00"))
   if logged>=kick: invalid.append(r["record_id"])
  except Exception: invalid.append(r["record_id"])
 eligible=[]
 for r in filtered:
  try:
   kick=datetime.fromisoformat(r["kickoff_utc"].replace("Z","+00:00"))
   logged=datetime.fromisoformat(r["logged_at_utc"].replace("Z","+00:00"))
   if r["logged_before_kickoff"]==1 and r["teams_reversed_after_logging"]==0 and not r["void_reason"] and logged<kick:
    eligible.append(r)
  except Exception:
   pass
 return {"schema":"tipsaudit-odds-snapshot-v1","source_url":URL,
  "source_generated_at":data.get("generated_at"),"retrieved_at_utc":now.isoformat(),
  "source_file_sha256":hashlib.sha256(raw).hexdigest(),
  "source_license":"CC-BY-4.0","attribution":"TipsAudit (https://tipsaudit.com)",
  "counts":{"source_predictions":data.get("count"),"five_league_rows":len(filtered),
   "pre_kickoff_non_reversed_nonvoid":len(eligible),
   "missing_taken_price":sum(r["prediction_odds_taken"] is None for r in eligible),
   "missing_closing_price":sum(r["prediction_closing_odds"] is None for r in eligible),
   "invalid_timestamp_order":len(invalid)},
  "matches":filtered,
  "policy":"Selective third-party prediction ledger only. Exact fixture reconciliation required. prediction_odds_taken is the publisher's recorded price, not necessarily market opening; prediction_closing_odds is the last pre-kickoff price held by publisher and may be hours/days old. Never treat as a complete fixture odds feed."}
def main():
 now=datetime.now(timezone.utc); stamp=now.strftime("%Y%m%dT%H%M%SZ")
 folder=OUT/stamp; folder.mkdir(parents=True,exist_ok=False)
 raw=fetch(); report=audit(raw,now)
 (folder/"latest.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
 OUT.mkdir(exist_ok=True)
 (OUT/"latest.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
 print(json.dumps({"source_generated_at":report["source_generated_at"],**report["counts"]},ensure_ascii=False))
 return 0 if report["counts"]["five_league_rows"] else 2
if __name__=="__main__": raise SystemExit(main())
