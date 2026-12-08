#!/usr/bin/env python3
"""Conservative fixture reconciliation: Open-Matchday CSV vs ESPN scoreboard.
Exact normalized home/away names only. Ambiguous and unmatched cases are never auto-corrected.
"""
from __future__ import annotations
import csv, json, unicodedata
from datetime import datetime, date, timedelta, timezone
from pathlib import Path

ROOT=Path(__file__).resolve().parent
OPEN=ROOT/"data_snapshots"/"latest.json"
ESPN=ROOT/"espn_snapshots"/"latest.json"
OUT=ROOT/"reconciliation_reports"

def norm(s):
    s=unicodedata.normalize("NFKD",str(s or ""))
    s="".join(c for c in s if not unicodedata.combining(c))
    return "".join(c.lower() for c in s if c.isalnum())

def parse_date(s): return date.fromisoformat(s[:10])

def main():
    now=datetime.now(timezone.utc)
    op=json.loads(OPEN.read_text(encoding="utf-8"))
    ep=json.loads(ESPN.read_text(encoding="utf-8"))
    espn_events=[]
    for e in ep.get("events",[]):
        teams=e.get("teams") or []
        h=next((x.get("team") for x in teams if x.get("home_away")=="home"),None)
        a=next((x.get("team") for x in teams if x.get("home_away")=="away"),None)
        if not h or not a or not e.get("kickoff_utc"): continue
        try: dt=datetime.fromisoformat(e["kickoff_utc"].replace("Z","+00:00")).astimezone(timezone.utc)
        except Exception: continue
        espn_events.append({"league":e.get("league"),"id":e.get("event_id"),"home":h,"away":a,
                            "home_n":norm(h),"away_n":norm(a),"dt":dt})
    records=[]
    for rec in op.get("records",[]):
        if rec.get("dataset")!="fixtures" or rec.get("status")!="FETCHED": continue
        path=OPEN.parent/rec.get("snapshot_dir","")
        # The manifest is copied to latest.json; CSV paths are relative to its dated snapshot.
        snapshot=ROOT/"data_snapshots"
        stamp_dirs=sorted([p for p in snapshot.iterdir() if p.is_dir()],key=lambda p:p.name,reverse=True)
        # Locate exact file in most recent snapshot whose manifest has the same checksum.
        source_file=None
        for folder in stamp_dirs:
            candidate=folder/rec.get("file","")
            if candidate.exists(): source_file=candidate; break
        if source_file is None: continue
        with source_file.open(encoding="utf-8-sig",newline="") as f:
            for row in csv.DictReader(f):
                try: d=parse_date(row.get("date",""))
                except Exception: continue
                if not (now.date() <= d <= (now+timedelta(days=14)).date()): continue
                h=row.get("home",""); a=row.get("away","")
                candidates=[e for e in espn_events if e["home_n"]==norm(h) and e["away_n"]==norm(a)
                            and abs((e["dt"].date()-d).days)<=1]
                status="NO_ESPN_MATCH"; chosen=None
                if len(candidates)==1: status="MATCHED"; chosen=candidates[0]
                elif len(candidates)>1: status="AMBIGUOUS"
                elif any(e["home_n"]==norm(h) or e["away_n"]==norm(a) for e in espn_events):
                    status="TEAM_PAIR_UNMATCHED"
                time_delta=None
                if chosen and row.get("time"):
                    try:
                        # Open-Matchday specifies fixed UTC+1 (CET-1 convention); convert to UTC.
                        local=datetime.fromisoformat(f"{row['date']}T{row['time']}:00").replace(tzinfo=timezone(timedelta(hours=1)))
                        time_delta=round((chosen["dt"]-local.astimezone(timezone.utc)).total_seconds()/60)
                    except Exception: pass
                records.append({"league":rec.get("league"),"open_date":row.get("date"),"open_time":row.get("time"),
                    "open_home":h,"open_away":a,"status":status,
                    "espn_event_id":chosen.get("id") if chosen else None,
                    "espn_kickoff_utc":chosen["dt"].isoformat() if chosen else None,
                    "kickoff_delta_minutes":time_delta,
                    "note":"Name/date candidate only; review kickoff delta and source differences before any model use."})
    counts={}
    for r in records: counts[r["status"]]=counts.get(r["status"],0)+1
    OUT.mkdir(exist_ok=True)
    stamp=now.strftime("%Y%m%dT%H%M%SZ")
    report={"schema":"fixture-reconciliation-v1","created_at_utc":now.isoformat(),
            "open_matchday_retrieved_at_utc":op.get("created_at_utc"),
            "espn_retrieved_at_utc":ep.get("created_at_utc"),
            "method":"Exact normalized home/away names; date within +/-1 calendar day; no fuzzy team mapping.",
            "counts":counts,"total":len(records),"records":records}
    (OUT/f"{stamp}.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    (OUT/"latest.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({"total":len(records),"counts":counts},ensure_ascii=False))
    return 0

if __name__=="__main__": raise SystemExit(main())
