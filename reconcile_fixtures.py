#!/usr/bin/env python3
"""Conservative, freshness-aware Open-Matchday ↔ ESPN fixture reconciliation."""
from __future__ import annotations
import csv, json, unicodedata
from datetime import datetime, date, timedelta, timezone
from pathlib import Path
from openfootball_reconciliation import canonical_team, load_registry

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

REGISTRY = load_registry()

def team_key(league,name,source="Open-Matchday"):
    return canonical_team(league, source, name, REGISTRY)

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

def within_reconciliation_horizon(open_date, today, horizon_days=21):
    """Include fixtures from today through the configured inclusive horizon."""
    day=parse_date(open_date)
    return today <= day <= today + timedelta(days=horizon_days)


def fixture_date_in_espn_window(open_date, espn_dates):
    """Out-of-window dates are NOT COMPARED, never classified as team mismatches."""
    if not espn_dates:
        return False
    day=parse_date(open_date)
    return min(espn_dates) <= day <= max(espn_dates)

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
                            "home_n":team_key(e.get("league"),h,"ESPN"),"away_n":team_key(e.get("league"),a,"ESPN"),"dt":dt})
    espn_event_dates=[event["dt"].date() for event in espn_events]
    espn_window_start=min(espn_event_dates).isoformat() if espn_event_dates else None
    espn_window_end=max(espn_event_dates).isoformat() if espn_event_dates else None
    records=[]
    for rec in op.get("records",[]):
        if rec.get("dataset")!="fixtures" or rec.get("status")!="FETCHED": continue
        source_file=ROOT/"data_snapshots"/rec.get("snapshot_dir","")/rec.get("file","")
        if not source_file.exists(): continue
        with source_file.open(encoding="utf-8-sig",newline="") as f:
            for row in csv.DictReader(f):
                try: d=parse_date(row.get("date",""))
                except (TypeError,ValueError): continue
                # Keep the reconciliation horizon aligned with the ESPN collector (today + 21 days).
                if not within_reconciliation_horizon(row.get("date", ""), now.date()): continue
                h=row.get("home",""); a=row.get("away","")
                base={"league":rec.get("league"),"open_date":row.get("date"),"open_time":row.get("time"),"open_home":h,"open_away":a}
                if open_status!="FRESH":
                    records.append({**base,"status":"SOURCE_OPEN_MATCHDAY_"+open_status}); continue
                if espn_status!="FRESH":
                    records.append({**base,"status":"SOURCE_ESPN_"+espn_status}); continue
                if not fixture_date_in_espn_window(row.get("date",""),espn_event_dates):
                    records.append({**base,"status":"OUTSIDE_ESPN_EVENT_WINDOW",
                        "espn_window_start":espn_window_start,"espn_window_end":espn_window_end})
                    continue
                candidates=[e for e in espn_events if e["league"]==rec.get("league")
                    and e["home_n"]==team_key(rec.get("league"),h,"Open-Matchday") and e["away_n"]==team_key(rec.get("league"),a,"Open-Matchday")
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
                    (e["home_n"]==team_key(rec.get("league"),h,"Open-Matchday") or e["away_n"]==team_key(rec.get("league"),h,"Open-Matchday")
                     or e["home_n"]==team_key(rec.get("league"),a,"Open-Matchday") or e["away_n"]==team_key(rec.get("league"),a,"Open-Matchday"))
                    for e in espn_events): status="TEAM_PAIR_UNMATCHED"
                records.append({**base,"status":status,
                    "espn_event_id":chosen.get("id") if chosen else None,
                    "espn_kickoff_utc":chosen["dt"].isoformat() if chosen else None,
                    "kickoff_delta_minutes":delta,
                    "note":"MATCHED requires fresh snapshots, explicit team identity and kickoff delta within 15 minutes; no fuzzy team mapping."})
    counts={}
    counts_by_league={}
    for row in records:
        counts[row["status"]]=counts.get(row["status"],0)+1
        league_counts=counts_by_league.setdefault(row["league"],{})
        league_counts[row["status"]]=league_counts.get(row["status"],0)+1
    OUT.mkdir(exist_ok=True)
    stamp=now.strftime("%Y%m%dT%H%M%SZ")
    unmatched_examples=[]
    for row in records:
        if row.get("status")=="MATCHED":
            continue
        league=row.get("league")
        canonical_teams={team_key(league,row.get("open_home")),team_key(league,row.get("open_away"))}
        related_events=[{
            "event_id":event.get("id"),"home":event.get("home"),"away":event.get("away"),
            "kickoff_utc":event.get("dt").isoformat() if event.get("dt") else None,
            "date_delta_days":(event.get("dt").date()-parse_date(row.get("open_date"))).days
                if event.get("dt") and row.get("open_date") else None
        } for event in espn_events if event.get("league")==league and
            (event.get("home_n") in canonical_teams or event.get("away_n") in canonical_teams)]
        unmatched_examples.append({
            "league":league,"open_date":row.get("open_date"),"open_time":row.get("open_time"),
            "home":row.get("open_home"),"away":row.get("open_away"),"status":row.get("status"),
            "related_espn_events":related_events[:10]
        })
    unmatched_examples=unmatched_examples[:25]
    report={"schema":"fixture-reconciliation-v2","created_at_utc":now.isoformat(),
        "open_matchday_retrieved_at_utc":op.get("created_at_utc"),"espn_retrieved_at_utc":ep.get("created_at_utc"),
        "open_matchday_snapshot_status":open_status,"espn_snapshot_status":espn_status,
        "espn_event_window_start":espn_window_start,"espn_event_window_end":espn_window_end,
        "max_snapshot_age_hours":MAX_SNAPSHOT_AGE_HOURS,"kickoff_tolerance_minutes":KICKOFF_TOLERANCE_MINUTES,
        "method":"Fresh source snapshots; explicit league-scoped aliases; direction-preserving identity; date candidate +/-1 day; MATCHED only when kickoff delta <=15 minutes.",
        "counts":counts,"counts_by_league":counts_by_league,"unmatched_examples":unmatched_examples,
        "total":len(records),"records":records}
    (OUT/f"{stamp}.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    (OUT/"latest.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({"total":len(records),"counts":counts,"counts_by_league":counts_by_league,
        "unmatched_examples":unmatched_examples,
        "open_matchday_snapshot_status":open_status,"espn_snapshot_status":espn_status},ensure_ascii=False))
    return 0

if __name__=="__main__": raise SystemExit(main())
