#!/usr/bin/env python3
"""Collect conservative ESPN soccer injury reports using team-scoped endpoints.

The league-wide endpoint is retained as a diagnostic only: it returned empty
payloads for all five leagues in the last verified run. Team-scoped reports are
queried for teams present in the current ESPN scoreboard window. Only explicit
player injury records become observations; empty/unsupported responses remain
UNKNOWN and never imply that a squad is fully fit.
"""
from __future__ import annotations
import argparse, csv, hashlib, json, time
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
    with urlopen(req,timeout=20) as response:
        raw=response.read()
        if not raw:
            raise ValueError("EMPTY_RESPONSE")
        return raw,json.loads(raw.decode("utf-8"))

def _parse_player_entries(entries):
    records=[]
    if not isinstance(entries,list):
        return None
    for entry in entries:
        if not isinstance(entry,dict):
            continue
        athlete=entry.get("athlete") or entry.get("player") or {}
        athlete_id=str(athlete.get("id") or entry.get("athleteId") or entry.get("playerId") or "").strip()
        athlete_name=str(athlete.get("displayName") or athlete.get("fullName") or athlete.get("name") or entry.get("athleteName") or "").strip()
        if not athlete_id or not athlete_name:
            continue
        injury_type=entry.get("type") or {}
        if not isinstance(injury_type,dict):
            injury_type={"name":str(injury_type)}
        fantasy=entry.get("fantasy") or {}
        records.append({
            "athlete_id":athlete_id,
            "athlete_name":athlete_name,
            "status":entry.get("status") or fantasy.get("status"),
            "type":injury_type.get("name") or injury_type.get("description") or injury_type.get("abbreviation"),
            "details":entry.get("detail") or entry.get("details") or entry.get("comment"),
            "date":entry.get("date") or entry.get("startDate"),
        })
    return records

def parse_injury_groups(payload):
    """Parse ESPN league injury report groups (one row per team)."""
    groups=payload.get("injuries") if isinstance(payload,dict) else None
    if not isinstance(groups,list):
        groups=payload.get("items") if isinstance(payload,dict) else None
    if not isinstance(groups,list):
        return None, "SCHEMA_UNKNOWN"
    parsed={}
    for group in groups:
        if not isinstance(group,dict):
            continue
        team=group.get("team") or {}
        team_id=str(team.get("id") or group.get("teamId") or group.get("id") or "").strip()
        entries=group.get("injuries")
        if not team_id or not isinstance(entries,list):
            continue
        records=_parse_player_entries(entries)
        if records is not None:
            parsed[team_id]=records
    return parsed, "PARSED"

def parse_team_injury_payload(payload, team_id):
    """Parse both ESPN team injury response variants without guessing empty data."""
    if not isinstance(payload,dict):
        return None, "SCHEMA_UNKNOWN"
    injuries=payload.get("injuries")
    if isinstance(injuries,list):
        # Some ESPN variants return grouped league objects even on team routes.
        has_team_groups=any(
            isinstance(group,dict) and isinstance(group.get("team"),dict)
            and isinstance(group.get("injuries"),list) for group in injuries
        )
        if has_team_groups:
            grouped,status=parse_injury_groups(payload)
            return grouped.get(str(team_id),[]), status
        records=_parse_player_entries(injuries)
        if records is not None:
            return records, "PARSED"
    items=payload.get("items")
    if isinstance(items,list):
        records=_parse_player_entries(items)
        if records is not None:
            return records, "PARSED"
    athletes=payload.get("athletes")
    if isinstance(athletes,list):
        records=[]
        for athlete in athletes:
            if not isinstance(athlete,dict):
                continue
            nested=athlete.get("injuries")
            if isinstance(nested,list):
                for injury in nested:
                    if isinstance(injury,dict):
                        merged=dict(injury)
                        merged["athlete"]=athlete.get("athlete") or athlete
                        records.extend(_parse_player_entries([merged]) or [])
        return records, "PARSED"
    return None, "SCHEMA_UNKNOWN"

def collect_team_injuries(scoreboard, retrieved_at, pause_seconds=0.15):
    """Use ESPN's league-level injury report; the team-specific route returns {}."""
    team_ids={league:set() for league in LEAGUES}
    for event in scoreboard.get("events",[]):
        league=event.get("league")
        if league not in team_ids:
            continue
        for team in event.get("teams",[]):
            team_id=str(team.get("team_id") or "").strip()
            if team_id:
                team_ids[league].add(team_id)

    league_payloads={}
    for league,slug in LEAGUES.items():
        url=f"https://site.api.espn.com/apis/site/v2/sports/soccer/{slug}/injuries"
        by_team={}
        source_urls={}
        source_hashes={}
        statuses={}
        try:
            raw,payload=fetch_json(url)
            digest=hashlib.sha256(raw).hexdigest()
            parsed,status=parse_injury_groups(payload)
            if parsed is None:
                for team_id in sorted(team_ids[league]):
                    statuses[team_id]={"status":"SCHEMA_UNKNOWN","sha256":digest,
                                       "top_level_keys":sorted(payload) if isinstance(payload,dict) else []}
            else:
                by_team=parsed
                for team_id in sorted(team_ids[league]):
                    records=by_team.get(team_id,[])
                    statuses[team_id]={
                        "status":"AVAILABLE_WITH_ENTRIES" if records else "EMPTY_UNVERIFIED",
                        "explicit_injury_records":len(records),"sha256":digest
                    }
                    source_urls[team_id]=url
                    source_hashes[team_id]=digest
        except HTTPError as exc:
            for team_id in sorted(team_ids[league]):
                statuses[team_id]={"status":"HTTP_ERROR","http_status":exc.code,"url":url}
        except (URLError,TimeoutError,ValueError) as exc:
            for team_id in sorted(team_ids[league]):
                statuses[team_id]={"status":"FETCH_ERROR","error":f"{type(exc).__name__}: {exc}"[:250],"url":url}
        league_payloads[league]={"teams":by_team,"team_urls":source_urls,
                                 "team_hashes":source_hashes,"team_status":statuses,
                                 "league_url":url}
        if pause_seconds:
            time.sleep(pause_seconds)
    return league_payloads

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
        by_team=payload_info.get("teams") or {}
        home=by_team.get(teams["home"],[])
        away=by_team.get(teams["away"],[])
        if not home and not away:
            continue
        value={"home":home,"away":away,
               "policy":"Explicitly reported injuries only; an absent player is not inferred fit."}
        evidence=[]
        urls=[]
        for team_id in (teams["home"],teams["away"]):
            digest=(payload_info.get("team_hashes") or {}).get(team_id)
            url=(payload_info.get("team_urls") or {}).get(team_id)
            if digest: evidence.append(digest)
            if url: urls.append(url)
        digest=hashlib.sha256("|".join(sorted(evidence)).encode()).hexdigest() if evidence else ""
        rows.append({
            "match_key":fixture["match_key"],"source":"espn","field":"injury",
            "value":json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(",",":")),
            "observed_at_utc":retrieved_at,"evidence_status":"EXPLICIT_INJURY_REPORT",
            "source_event_id":event_id,"source_url":";".join(urls),
            "snapshot_sha256":digest,
        })
    return rows

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--root",default=".")
    parser.add_argument("--pause-seconds",type=float,default=0.15)
    args=parser.parse_args()
    root=Path(args.root)
    fixtures=list(csv.DictReader(open(root/"normalized_data"/"normalized_fixtures.csv",encoding="utf-8-sig",newline="")))
    scoreboard=json.loads((root/"espn_snapshots"/"latest.json").read_text(encoding="utf-8"))
    now=datetime.now(timezone.utc).isoformat().replace("+00:00","Z")
    league_payloads=collect_team_injuries(scoreboard,now,max(0,args.pause_seconds))
    rows=build_observations(fixtures,scoreboard,league_payloads,now)
    obs_path=root/"normalized_data"/"normalized_observations.csv"
    existing=list(csv.DictReader(open(obs_path,encoding="utf-8-sig",newline="")))
    kept=[r for r in existing if not (r.get("source")=="espn" and r.get("field")=="injury")]
    with open(obs_path,"w",encoding="utf-8",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=OBS_FIELDS,extrasaction="ignore");writer.writeheader();writer.writerows(kept+rows)
    with open(root/"normalized_data"/"espn_injury_observations.csv","w",encoding="utf-8",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=OBS_FIELDS);writer.writeheader();writer.writerows(rows)
    league_status={}
    for league,info in league_payloads.items():
        statuses=list(info["team_status"].values())
        league_status[league]={
            "teams_queried":len(statuses),
            "teams_with_explicit_injuries":sum(x.get("status")=="AVAILABLE_WITH_ENTRIES" for x in statuses),
            "teams_empty_unverified":sum(x.get("status")=="EMPTY_UNVERIFIED" for x in statuses),
            "teams_with_errors":sum(x.get("status") in {"HTTP_ERROR","FETCH_ERROR","SCHEMA_UNKNOWN"} for x in statuses),
            "explicit_injury_records":sum(x.get("explicit_injury_records",0) for x in statuses),
            "team_status":info["team_status"],
        }
    summary={"schema":"espn-team-injury-feed-audit-v1","retrieved_at_utc":now,
             "league_status":league_status,"fixture_observations":len(rows),
             "policy":"Only explicit player injury records become observations. Empty, unsupported and failed team responses remain UNKNOWN."}
    (root/"normalized_data"/"espn_injury_feed_audit.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(summary,ensure_ascii=False))
    return 0

if __name__=="__main__":
    raise SystemExit(main())
