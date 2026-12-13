#!/usr/bin/env python3
"""Select one nearest upcoming fixture per major league for a private provider probe."""
from __future__ import annotations
import argparse,csv,json
from datetime import datetime,timedelta,timezone
from pathlib import Path

LEAGUES=("Premier League","La Liga","Bundesliga","Serie A","Ligue 1")

def parse_utc(value):
    if not value: return None
    try: dt=datetime.fromisoformat(str(value).replace("Z","+00:00"))
    except ValueError: return None
    if dt.tzinfo is None or dt.utcoffset() is None: return None
    return dt.astimezone(timezone.utc)

def truthy(value):
    return str(value or "").strip().casefold() in {"1","true","yes","y"}

def select_targets(rows,now=None,days=14,require_all=True,max_snapshot_age_hours=72):
    now=now or datetime.now(timezone.utc)
    if now.tzinfo is None: raise ValueError("now must be timezone-aware")
    end=now.astimezone(timezone.utc)+timedelta(days=days)
    selected={}
    invalid_timestamps=0
    invalid_provenance=0
    completed_skipped=0
    for row in rows:
        league=(row.get("league") or "").strip()
        if league not in LEAGUES: continue
        if truthy(row.get("is_completed")) or str(row.get("match_status") or "").upper()=="COMPLETED":
            completed_skipped+=1; continue
        source=(row.get("primary_source") or "").strip().casefold()
        digest=(row.get("primary_snapshot_sha256") or "").strip()
        captured=parse_utc(row.get("primary_retrieved_at_utc"))
        content_digest=(row.get("primary_source_content_sha256") or "").strip()
        content_updated=parse_utc(row.get("primary_source_content_updated_at_utc"))
        if (source!="open-matchday" or len(digest)!=64 or captured is None
                or len(content_digest)!=64 or content_updated is None
                or row.get("primary_source_content_freshness_status")!="FRESH"):
            invalid_provenance+=1; continue
        age=(now.astimezone(timezone.utc)-captured).total_seconds()/3600
        content_age=(now.astimezone(timezone.utc)-content_updated).total_seconds()/3600
        if (age < -5/60 or age > max_snapshot_age_hours
                or content_age < -5/60 or content_age > max_snapshot_age_hours):
            invalid_provenance+=1; continue
        kickoff=parse_utc(row.get("kickoff_utc"))
        if kickoff is None:
            invalid_timestamps+=1; continue
        if not now.astimezone(timezone.utc)<kickoff<=end: continue
        home=(row.get("home_team") or "").strip()
        away=(row.get("away_team") or "").strip()
        if not home or not away: continue
        current=selected.get(league)
        if current is None or kickoff<current[0]:
            selected[league]=(kickoff,{"date":kickoff.date().isoformat(),"league":league,
                                      "home_team":home,"away_team":away})
    missing=[league for league in LEAGUES if league not in selected]
    if require_all and missing:
        raise ValueError("no eligible upcoming fixture within window for: "+", ".join(missing))
    targets=[selected[league][1] for league in LEAGUES if league in selected]
    return {"targets":targets,"missing_leagues":missing,
            "invalid_timestamps_skipped":invalid_timestamps,
            "invalid_provenance_or_stale_snapshot_rows_skipped":invalid_provenance,
            "completed_rows_skipped":completed_skipped,"window_days":days}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--fixtures",required=True)
    p.add_argument("--out",required=True)
    p.add_argument("--days",type=int,default=14)
    a=p.parse_args()
    if not 1<=a.days<=30:p.error("--days must be 1..30")
    with open(a.fixtures,encoding="utf-8-sig",newline="") as f:
        rows=list(csv.DictReader(f))
    result=select_targets(rows,days=a.days)
    out=Path(a.out);out.parent.mkdir(parents=True,exist_ok=True)
    with out.open("w",encoding="utf-8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=["date","league","home_team","away_team"])
        w.writeheader();w.writerows(result["targets"])
    print(json.dumps({k:v for k,v in result.items() if k!="targets"}|
                     {"target_count":len(result["targets"]),"output":str(out)},
                     ensure_ascii=False,indent=2))
if __name__=="__main__":main()
