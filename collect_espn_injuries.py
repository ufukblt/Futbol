#!/usr/bin/env python3
"""Collect conservative league-level ESPN soccer injury reports.

Only explicit player injury records are emitted. An empty or unsupported ESPN
feed is UNKNOWN, never evidence that a squad has no injuries.
"""
from __future__ import annotations
import argparse, csv, hashlib, json
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

LEAGUES = {
    "Premier League": "eng.1",
    "La Liga": "esp.1",
    "Bundesliga": "ger.1",
    "Serie A": "ita.1",
    "Ligue 1": "fra.1",
}
OBS_FIELDS = ["match_key","source","field","value","observed_at_utc",
              "evidence_status","source_event_id","source_url","snapshot_sha256"]

def fetch_json(url):
    req=Request(url,headers={"User-Agent":"Mozilla/5.0 FutbolModel/1.0","Accept":"application/json"})
    with urlopen(req,timeout=25) as response:
        raw=response.read()
        return raw,json.loads(raw.decode("utf-8"))

def parse_injury_groups(payload):
    groups=payload.get("injuries") if isinstance(payload,dict) else None
    if not isinstance(groups,list):
        return None, "SCHEMA_UNKNOWN"
    parsed={}
    for group in groups:
        if not isinstance(group,dict):
            continue
        team=group.get("team") or {}
        team_id=str(team.get("id") or group.get("teamId") or "").strip()
        if not team_id:
            continue
        entries=group.get("injuries")
        if not isinstance(entries,list):
            continue
        records=[]
        for entry in entries:
            if not isinstance(entry,dict):
                continue
            athlete=entry.get("athlete") or {}
            athlete_id=str(athlete.get("id") or "").strip()
            athlete_name=str(athlete.get("displayName") or athlete.get("fullName") or "").strip()
            if not athlete_id or not athlete_name:
                continue
            injury_type=entry.get("type") or {}
            fantasy=entry.get("fantasy") or {}
            records.append({
                "athlete_id":athlete_id,
                "athlete_name":athlete_name,
                "status":entry.get("status") or fantasy.get("status"),
                "type":injury_type.get("name") or injury_type.get("description") or injury_type.get("abbreviation"),
                "details":entry.get("detail") or entry.get("details"),
                "date":entry.get("date"),
            })
        parsed[team_id]=records
    return parsed, "PARSED"

def build_observations(fixtures, scoreboard, league_payloads, retrieved_at):
    events={str(e.get("event_id")):e for e in scoreboard.get("events",[]) if e.get("event_id")}
    rows=[]
    for fixture in fixtures:
        event_id=str(fixture.get("espn_event_id") or "").strip()
        event=events.get(event_id)
        if not event:
            continue
        teams={str(t.get("home_away")):str(t.get("team_id") or "") for t in event.get("teams",[]) if isinstance(t,dict)}
        if not teams.get("home") or not teams.get("away"):
            continue
        payload_info=league_payloads.get(fixture.get("league"),{})
        by_team=payload_info.get("teams")
        if not isinstance(by_team,dict):
            continue
        home=by_team.get(teams["home"],[])
        away=by_team.get(teams["away"],[])
        if not home and not away:
            continue
        value={"home":home,"away":away,
               "policy":"Explicitly reported injuries only; an absent player is not inferred fit."}
        rows.append({
            "match_key":fixture["match_key"],"source":"espn","field":"injury",
            "value":json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(",",":")),
            "observed_at_utc":retrieved_at,"evidence_status":"EXPLICIT_INJURY_REPORT",
            "source_event_id":event_id,
            "source_url":payload_info.get("url",""),
            "snapshot_sha256":payload_info.get("sha256",""),
        })
    return rows

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--root",default=".")
    args=parser.parse_args()
    root=Path(args.root)
    fixtures=list(csv.DictReader(open(root/"normalized_data"/"normalized_fixtures.csv",encoding="utf-8-sig",newline="")))
    scoreboard=json.loads((root/"espn_snapshots"/"latest.json").read_text(encoding="utf-8"))
    now=datetime.now(timezone.utc).isoformat().replace("+00:00","Z")
    league_payloads={}
    feed_status={}
    for league,slug in LEAGUES.items():
        url=f"https://site.api.espn.com/apis/site/v2/sports/soccer/{slug}/injuries"
        try:
            raw,payload=fetch_json(url)
            teams,status=parse_injury_groups(payload)
            digest=hashlib.sha256(raw).hexdigest()
            league_payloads[league]={"teams":teams,"url":url,"sha256":digest}
            if status!="PARSED":
                feed_status[league]={"status":status,"sha256":digest,"top_level_keys":sorted(payload) if isinstance(payload,dict) else []}
            else:
                count=sum(len(v) for v in teams.values())
                feed_status[league]={"status":"AVAILABLE_WITH_ENTRIES" if count else "EMPTY_UNVERIFIED",
                                     "team_groups":len(teams),"explicit_injury_records":count,
                                     "sha256":digest,"top_level_keys":sorted(payload)}
        except HTTPError as exc:
            feed_status[league]={"status":"HTTP_ERROR","http_status":exc.code,"url":url}
            league_payloads[league]={"teams":None,"url":url,"sha256":""}
        except (URLError,TimeoutError,ValueError) as exc:
            feed_status[league]={"status":"FETCH_ERROR","error":f"{type(exc).__name__}: {exc}"[:300],"url":url}
            league_payloads[league]={"teams":None,"url":url,"sha256":""}
    rows=build_observations(fixtures,scoreboard,league_payloads,now)
    obs_path=root/"normalized_data"/"normalized_observations.csv"
    existing=list(csv.DictReader(open(obs_path,encoding="utf-8-sig",newline="")))
    kept=[r for r in existing if not (r.get("source")=="espn" and r.get("field")=="injury")]
    with open(obs_path,"w",encoding="utf-8",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=OBS_FIELDS,extrasaction="ignore");writer.writeheader();writer.writerows(kept+rows)
    with open(root/"normalized_data"/"espn_injury_observations.csv","w",encoding="utf-8",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=OBS_FIELDS);writer.writeheader();writer.writerows(rows)
    summary={"schema":"espn-injury-feed-audit-v1","retrieved_at_utc":now,
             "league_status":feed_status,"fixture_observations":len(rows),
             "policy":"EMPTY_UNVERIFIED and HTTP/FETCH errors remain UNKNOWN; only explicit athlete injury records become observations."}
    (root/"normalized_data"/"espn_injury_feed_audit.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(summary,ensure_ascii=False))
    return 0

if __name__=="__main__":
    raise SystemExit(main())
