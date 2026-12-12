#!/usr/bin/env python3
"""Conservative, freshness-aware Open-Matchday ↔ ESPN fixture reconciliation."""
from __future__ import annotations
import csv, json, unicodedata
from datetime import datetime, date, timedelta, timezone
from pathlib import Path

ROOT=Path(__file__).resolve().parent
OPEN=ROOT/"data_snapshots"/"latest.json"
ESPN=ROOT/"espn_snapshots"/"latest.json"
OUT=ROOT/"reconciliation_reports"
MAX_SNAPSHOT_AGE_HOURS=72
KICKOFF_TOLERANCE_MINUTES=15

def norm(s):
    s=unicodedata.normalize("NFKD",str(s or ""))
    s="".join(c for c in s if not unicodedata.combining(c))
    return "".join(c.lower() for c in s if c.isalnum())

ALIASES={
 "Premier League":{"bournemouth":"afc bournemouth","brighton":"brighton hove albion","coventry":"coventry city","hull":"hull city","ipswich":"ipswich town","leeds":"leeds united","man city":"manchester city","man utd":"manchester united","newcastle":"newcastle united","nottm forest":"nottingham forest","spurs":"tottenham hotspur"},
 "La Liga":{"atletico de madrid":"atletico madrid","ca osasuna":"osasuna","celta":"celta vigo","deportivo alaves":"alaves","elche cf":"elche","fc barcelona":"barcelona","getafe cf":"getafe","levante ud":"levante","malaga cf":"malaga","r racing club":"racing santander","rc deportivo":"deportivo","rcd espanyol de barcelona":"espanyol","sevilla fc":"sevilla","valencia cf":"valencia","villarreal cf":"villarreal"},
 "Bundesliga":{"1 fc koln":"fc cologne","1 fsv mainz 05":"mainz","bayer 04 leverkusen":"bayer leverkusen","fc bayern munchen":"bayern munich","fc schalke 04":"schalke 04","hamburger sv":"hamburg sv","sv 07 elversberg":"sv elversberg","sv werder bremen":"werder bremen"},
 "Serie A":{"milan":"ac milan","roma":"as roma"},
 "Ligue 1":{"angers sco":"angers","estac troyes":"troyes","fc lorient":"lorient","havre athletic club":"le havre ac","losc lille":"lille","le mans fc":"le mans","ogc nice":"nice","olympique lyonnais":"lyon","olympique de marseille":"marseille","rc lens":"lens","rc strasbourg alsace":"strasbourg","stade brestois 29":"brest","stade rennais fc":"stade rennais","toulouse fc":"toulouse"}
}

def team_key(league,name):
    raw=norm(name)
    return {norm(k):norm(v) for k,v in ALIASES.get(league,{}).items()}.get(raw,raw)

def parse_date(s):
    return date.fromisoformat(s[:10])

def snapshot_status(manifest, now=None, max_age_hours=MAX_SNAPSHOT_AGE_HOURS):
    now=now or datetime.now(timezone.utc)
    stamp=manifest.get("created_at_utc")
    if not stamp: return "UNKNOWN"
    try:
        captured=datetime.fromisoformat(str(stamp).replace("Z","+00:00"))
        if captured.tzinfo is None or captured.utcoffset() is None: return "UNKNOWN"
        age=(now-captured.astimezone(timezone.utc)).total_seconds()/3600
    except (TypeError,ValueError): return "UNKNOWN"
    if age < -5/60: return "FUTURE"
    if age > max_age_hours: return "STALE"
    return "FRESH"

def parse_espn_kickoff(value):
    if not value: return None
    try:
        dt=datetime.fromisoformat(str(value).replace("Z","+00:00"))
        if dt.tzinfo is None or dt.utcoffset() is None: return None
        return dt.astimezone(timezone.utc)
    except (TypeError,ValueError): return None

def kickoff_delta_minutes(open_day,open_clock,espn_utc):
    if not open_day or not open_clock or espn_utc is None: return None
    try:
        # Preserve the source convention used by the existing collector: UTC+01.
        source_dt=datetime.fromisoformat(f"{open_day}T{open_clock}:00").replace(tzinfo=timezone(timedelta(hours=1)))
        return round((espn_utc-source_dt.astimezone(timezone.utc)).total_seconds()/60)
    except (TypeError,ValueError): return None

def main():
    now=datetime.now(timezone.utc)
    op=json.loads(OPEN.read_text(encoding="utf-8"))
    ep=json.loads(ESPN.read_text(encoding="utf-8"))
    open_status=snapshot_status(op,now)
    espn_status=snapshot_status(ep,now)
    espn_events=[]
    for e in ep.get("events",[]):
        teams=e.get("teams") or []
        h=next((x.get("team") for x in teams if x.get("home_away")=="home"),None)
        a=next((x.get("team") for x in teams if x.get("home_away")=="away"),None)
        dt=parse_espn_kickoff(e.get("kickoff_utc"))
        if not h or not a or dt is None: continue
        espn_events.append({"league":e.get("league"),"id":e.get("event_id"),"home":h,"away":a,
                            "home_n":norm(h),"away_n":norm(a),"dt":dt})
    records=[]
    for rec in op.get("records",[]):
        if rec.get("dataset")!="fixtures" or rec.get("status")!="FETCHED": continue
        source_file=ROOT/"data_snapshots"/rec.get("snapshot_dir","")/rec.get("file","")
        if not source_file.exists(): continue
        with source_file.open(encoding="utf-8-sig",newline="") as f:
            for row in csv.DictReader(f):
                try: d=parse_date(row.get("date",""))
                except (TypeError,ValueError): continue
                if not (now.date() <= d <= (now+timedelta(days=14)).date()): continue
                h=row.get("home",""); a=row.get("away","")
                base={"league":rec.get("league"),"open_date":row.get("date"),"open_time":row.get("time"),"open_home":h,"open_away":a}
                if open_status!="FRESH":
                    records.append({**base,"status":"SOURCE_OPEN_MATCHDAY_"+open_status}); continue
                if espn_status!="FRESH":
                    records.append({**base,"status":"SOURCE_ESPN_"+espn_status}); continue
                candidates=[e for e in espn_events if e["league"]==rec.get("league")
                    and e["home_n"]==team_key(rec.get("league"),h) and e["away_n"]==team_key(rec.get("league"),a)
                    and abs((e["dt"].date()-d).days)<=1]
                status="NO_ESPN_MATCH"; chosen=None; delta=None
                if len(candidates)==1:
                    chosen=candidates[0]
                    delta=kickoff_delta_minutes(row.get("date"),row.get("time"),chosen["dt"])
                    if delta is None: status="KICKOFF_UNKNOWN"
                    elif abs(delta)<=KICKOFF_TOLERANCE_MINUTES: status="MATCHED"
                    else: status="KICKOFF_CONFLICT"
                elif len(candidates)>1: status="AMBIGUOUS"
                elif any(e["league"]==rec.get("league") and
                    (e["home_n"]==team_key(rec.get("league"),h) or e["away_n"]==team_key(rec.get("league"),h)
                     or e["home_n"]==team_key(rec.get("league"),a) or e["away_n"]==team_key(rec.get("league"),a))
                    for e in espn_events): status="TEAM_PAIR_UNMATCHED"
                records.append({**base,"status":status,
                    "espn_event_id":chosen.get("id") if chosen else None,
                    "espn_kickoff_utc":chosen["dt"].isoformat() if chosen else None,
                    "kickoff_delta_minutes":delta,
                    "note":"MATCHED requires fresh snapshots, explicit team identity and kickoff delta within 15 minutes; no fuzzy team mapping."})
    counts={}
    for row in records: counts[row["status"]]=counts.get(row["status"],0)+1
    OUT.mkdir(exist_ok=True)
    stamp=now.strftime("%Y%m%dT%H%M%SZ")
    report={"schema":"fixture-reconciliation-v2","created_at_utc":now.isoformat(),
        "open_matchday_retrieved_at_utc":op.get("created_at_utc"),"espn_retrieved_at_utc":ep.get("created_at_utc"),
        "open_matchday_snapshot_status":open_status,"espn_snapshot_status":espn_status,
        "max_snapshot_age_hours":MAX_SNAPSHOT_AGE_HOURS,"kickoff_tolerance_minutes":KICKOFF_TOLERANCE_MINUTES,
        "method":"Fresh source snapshots; explicit league-scoped aliases; direction-preserving identity; date candidate +/-1 day; MATCHED only when kickoff delta <=15 minutes.",
        "counts":counts,"total":len(records),"records":records}
    (OUT/f"{stamp}.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    (OUT/"latest.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({"total":len(records),"counts":counts,"open_matchday_snapshot_status":open_status,"espn_snapshot_status":espn_status},ensure_ascii=False))
    return 0

if __name__=="__main__": raise SystemExit(main())
