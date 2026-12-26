#!/usr/bin/env python3
"""Conservative fixture reconciliation using explicit league-scoped team aliases."""
from __future__ import annotations
import csv, json, unicodedata
from collections import Counter
from datetime import datetime, date, timedelta, timezone
from pathlib import Path

ROOT=Path(__file__).resolve().parent
OPEN=ROOT/"data_snapshots"/"latest.json"
ESPN=ROOT/"espn_snapshots"/"latest.json"
OUT=ROOT/"reconciliation_reports"
DAYS_AHEAD=60  # aligned with the 60-day ESPN scoreboard collection horizon

# Explicit stale-source exception, not a kickoff override. Open-Matchday still
# carries the earlier Jan 9 18:30 schedule; the official LaLiga match page now
# lists Jan 10 15:15. Since the ESPN timestamp timezone cannot independently
# settle the one-hour difference, this fixture is excluded until source clocks
# agree. Official: https://www.laliga.com/es-MA/partido/temporada-2026-2027-laliga-ea-sports-valencia-cf-malaga-cf-19
# Earlier schedule notice: https://www.malagahoy.es/malaga_cf/horarios-tv-jornada-19-primera_0_2008752566.html
KNOWN_STALE_FIXTURE_OVERRIDES = {
    ("La Liga", "2027-01-09", "valenciacf", "malagacf"): {
        "status": "STALE_SOURCE_SUPERSEDED",
        "official_date": "2027-01-10",
        "official_time_local": "15:15",
        "official_source_url": "https://www.laliga.com/es-MA/partido/temporada-2026-2027-laliga-ea-sports-valencia-cf-malaga-cf-19",
        "previous_schedule_source_url": "https://www.malagahoy.es/malaga_cf/horarios-tv-jornada-19-primera_0_2008752566.html",
        "note": "Open-Matchday Jan 9 18:30 is stale; official LaLiga page lists Jan 10 15:15. Excluded because timezone-normalized official kickoff is not independently reconciled to ESPN within the 5-minute tolerance."
    },
    ("Ligue 1", "2027-02-05", "parissaintgermain", "olympiquedemarseille"): {
        "status": "STALE_SOURCE_SUPERSEDED",
        "official_date": "2027-02-07",
        "official_time_local": "20:45",
        "official_source_url": "https://www.lfp.fr/assets/L1_MD_2627_CALENDRIER_SOMBRE_920e8f5afd.pdf#page=2",
        "previous_schedule_source_url": "https://www.psg.fr/en/mens-football/fixtures/season/2026-27",
        "note": "Open-Matchday Feb 5 record is stale; official LFP calendar and PSG fixture page list the Ligue 1 match on Feb 7. Excluded rather than guessing a corrected kickoff."
    }
}

def stale_fixture_override(league, open_date, home, away):
    key=(league,open_date,norm(home),norm(away))
    return KNOWN_STALE_FIXTURE_OVERRIDES.get(key)

def norm(s):
    s=unicodedata.normalize("NFKD",str(s or ""))
    s="".join(c for c in s if not unicodedata.combining(c))
    return "".join(c.lower() for c in s if c.isalnum())

# Explicit, league-scoped source-name crosswalk. No fuzzy matching is permitted.
ALIASES={
 "Premier League":{
  "bournemouth":"afc bournemouth","brighton":"brighton hove albion","coventry":"coventry city",
  "hull":"hull city","ipswich":"ipswich town","leeds":"leeds united","man city":"manchester city",
  "man utd":"manchester united","newcastle":"newcastle united","nottm forest":"nottingham forest",
  "spurs":"tottenham hotspur"},
 "La Liga":{
  "atletico de madrid":"atletico madrid","ca osasuna":"osasuna","celta":"celta vigo",
  "deportivo alaves":"alaves","elche cf":"elche","fc barcelona":"barcelona",
  "getafe cf":"getafe","levante ud":"levante","malaga cf":"malaga",
  "r racing club":"racing santander","rc deportivo":"deportivo",
  "rcd espanyol de barcelona":"espanyol","sevilla fc":"sevilla",
  "valencia cf":"valencia","villarreal cf":"villarreal"},
 "Bundesliga":{
  "1 fc koln":"fc cologne","1 fsv mainz 05":"mainz","bayer 04 leverkusen":"bayer leverkusen",
  "fc bayern munchen":"bayern munich","fc schalke 04":"schalke 04","hamburger sv":"hamburg sv",
  "sv 07 elversberg":"sv elversberg","sv werder bremen":"werder bremen"},
 "Serie A":{"milan":"ac milan","roma":"as roma"},
 "Ligue 1":{
  "angers sco":"angers","estac troyes":"troyes","fc lorient":"lorient",
  "havre athletic club":"le havre ac","losc lille":"lille","le mans fc":"le mans",
  "ogc nice":"nice","olympique lyonnais":"lyon","olympique de marseille":"marseille",
  "rc lens":"lens","rc strasbourg alsace":"strasbourg","stade brestois 29":"brest",
  "stade rennais fc":"stade rennais","toulouse fc":"toulouse"}
}

def team_key(league,name):
    raw=norm(name)
    alias_map={norm(k):norm(v) for k,v in ALIASES.get(league,{}).items()}
    return alias_map.get(raw,raw)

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
        source_file=ROOT/"data_snapshots"/rec.get("snapshot_dir","")/rec.get("file","")
        if not source_file.exists(): continue
        with source_file.open(encoding="utf-8-sig",newline="") as f:
            for row in csv.DictReader(f):
                try: d=parse_date(row.get("date",""))
                except Exception: continue
                if not (now.date() <= d <= (now+timedelta(days=DAYS_AHEAD)).date()): continue
                h=row.get("home",""); a=row.get("away","")
                candidates=[e for e in espn_events if e["league"]==rec.get("league") and e["home_n"]==team_key(rec.get("league"),h) and e["away_n"]==team_key(rec.get("league"),a)
                            and abs((e["dt"].date()-d).days)<=1]
                status="NO_ESPN_MATCH"; chosen=None
                if len(candidates)==1: status="MATCHED"; chosen=candidates[0]
                elif len(candidates)>1: status="AMBIGUOUS"
                elif any(e["league"]==rec.get("league") and (e["home_n"]==team_key(rec.get("league"),h) or e["away_n"]==team_key(rec.get("league"),h) or e["home_n"]==team_key(rec.get("league"),a) or e["away_n"]==team_key(rec.get("league"),a)) for e in espn_events):
                    status="TEAM_PAIR_UNMATCHED"
                time_delta=None
                kickoff_time_status="UNAVAILABLE"
                if chosen and row.get("time") in {"00:00","01:00"}:
                    # Repeated 00:00/01:00 future-round times are source placeholders,
                    # not a verified kickoff. Keep ESPN time as the time source; do not compare.
                    kickoff_time_status="UNVERIFIED_PLACEHOLDER"
                elif chosen and row.get("time"):
                    try:
                        # Open-Matchday specifies fixed UTC+1 (CET-1 convention); convert to UTC.
                        local=datetime.fromisoformat(f"{row['date']}T{row['time']}:00").replace(tzinfo=timezone(timedelta(hours=1)))
                        time_delta=round((chosen["dt"]-local.astimezone(timezone.utc)).total_seconds()/60)
                        kickoff_time_status="VERIFIED_COMPARABLE"
                    except Exception:
                        kickoff_time_status="UNVERIFIED_PARSE_ERROR"
                override=stale_fixture_override(rec.get("league"),row.get("date"),h,a) if chosen else None
                if override:
                    status=override["status"]
                    kickoff_time_status="STALE_OPENMATCHDAY_SCHEDULE"
                    time_delta=None
                records.append({"league":rec.get("league"),"open_date":row.get("date"),"open_time":row.get("time"),
                    "open_home":h,"open_away":a,"status":status,
                    "espn_event_id":chosen.get("id") if chosen else None,
                    "espn_kickoff_utc":chosen["dt"].isoformat() if chosen else None,
                    "kickoff_delta_minutes":time_delta,"kickoff_time_status":kickoff_time_status,
                    "official_schedule_override":override,
                    "note":override["note"] if override else "Exact team-pair/date match. ESPN supplies kickoff when Open-Matchday time is an unverified placeholder; otherwise retain and review the source time delta."})
    counts={}
    for r in records: counts[r["status"]]=counts.get(r["status"],0)+1
    stale_source_records=[r for r in records if r["status"]=="STALE_SOURCE_SUPERSEDED"]
    team_pair_unmatched=[r for r in records if r["status"]=="TEAM_PAIR_UNMATCHED"]
    team_pair_unmatched_examples=[{
        "league":r["league"],"date":r["open_date"],"home":r["open_home"],"away":r["open_away"],
        "espn_event_id":r.get("espn_event_id"),"note":r.get("note")
    } for r in team_pair_unmatched[:10]]
    kickoff_mismatches=[
        r for r in records
        if r["status"]=="MATCHED" and r["kickoff_delta_minutes"] is not None
        and abs(r["kickoff_delta_minutes"])>5
    ]
    mismatch_by_league=dict(Counter(r["league"] for r in kickoff_mismatches))
    mismatch_examples=[{
        "league":r["league"],"date":r["open_date"],"home":r["open_home"],"away":r["open_away"],
        "open_matchday_time":r["open_time"],"espn_kickoff_utc":r["espn_kickoff_utc"],
        "delta_minutes":r["kickoff_delta_minutes"],"time_status":r["kickoff_time_status"],
    } for r in kickoff_mismatches[:10]]
    OUT.mkdir(exist_ok=True)
    stamp=now.strftime("%Y%m%dT%H%M%SZ")
    report={"schema":"fixture-reconciliation-v1","created_at_utc":now.isoformat(),
            "open_matchday_retrieved_at_utc":op.get("created_at_utc"),
            "espn_retrieved_at_utc":ep.get("created_at_utc"),
            "method":"Exact normalized home/away names after explicit league-scoped alias crosswalk; date within +/-1 calendar day; no fuzzy team mapping. Repeated 00:00/01:00 future-round times are marked unverified placeholders, not converted into a kickoff.",
            "counts":counts,"total":len(records),"kickoff_mismatch_count":len(kickoff_mismatches),"kickoff_mismatch_by_league":mismatch_by_league,"stale_source_record_count":len(stale_source_records),"kickoff_mismatch_examples":mismatch_examples,"records":records}
    (OUT/f"{stamp}.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    (OUT/"latest.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({"total":len(records),"counts":counts,"kickoff_mismatch_count":len(kickoff_mismatches),"kickoff_mismatch_by_league":mismatch_by_league,"kickoff_mismatch_examples":mismatch_examples,"stale_source_record_count":len(stale_source_records),"stale_source_records":[{"league":r["league"],"date":r["open_date"],"home":r["open_home"],"away":r["open_away"],"official_date":r["official_schedule_override"]["official_date"],"official_time_local":r["official_schedule_override"]["official_time_local"]} for r in stale_source_records],"team_pair_unmatched_count":len(team_pair_unmatched),"team_pair_unmatched_examples":team_pair_unmatched_examples},ensure_ascii=False))
    return 0

if __name__=="__main__": raise SystemExit(main())
