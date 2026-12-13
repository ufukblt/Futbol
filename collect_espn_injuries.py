#!/usr/bin/env python3
"""Collect conservative ESPN soccer injury reports using the league endpoint only.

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
    """Use the league endpoint only; ESPN team-scoped soccer routes returned {}."""
    league_payloads={}
    for league,slug in LEAGUES.items():
        url=f"https://site.api.espn.com/apis/site/v2/sports/soccer/{slug}/injuries"
        try:
            raw,payload=fetch_json(url)
            by_team,status=parse_injury_groups(payload)
            digest=hashlib.sha256(raw).hexdigest()
            groups=payload.get("injuries") if isinstance(payload,dict) else None
            container_key="injuries"
            if not isinstance(groups,list) and isinstance(payload,dict):
                groups=payload.get("items")
                container_key="items"
            groups=groups if isinstance(groups,list) else []
            sample=next((g for g in groups if isinstance(g,dict)),{})
            sample_entries=sample.get("injuries") if isinstance(sample,dict) else None
            if by_team is None:
                by_team={}
            total=sum(len(v) for v in by_team.values())
            feed_status={
                "status":"AVAILABLE_WITH_ENTRIES" if total else ("EMPTY_UNVERIFIED" if status=="PARSED" else status),
                "team_groups":len(by_team),
                "explicit_injury_records":total,
                "sha256":digest,
                "top_level_keys":sorted(payload) if isinstance(payload,dict) else [],
                "payload_group_count":len(groups),
                "payload_container":container_key if groups else None,
                "sample_group_keys":sorted(sample) if sample else [],
                "sample_team_id":str((sample.get("team") or {}).get("id") or sample.get("teamId") or sample.get("id") or "") if sample else None,
                "sample_injury_entry_count":len(sample_entries) if isinstance(sample_entries,list) else None,
                "sample_injury_entry_keys":sorted(sample_entries[0]) if isinstance(sample_entries,list) and sample_entries and isinstance(sample_entries[0],dict) else [],
                "url":url,
            }
            league_payloads[league]={
                "teams":by_team,
                "team_urls":{team_id:url for team_id in by_team},
                "team_hashes":{team_id:digest for team_id in by_team},
                "feed_status":feed_status,
                "team_status":{"league_feed":feed_status},
            }
        except HTTPError as exc:
            feed_status={"status":"HTTP_ERROR","http_status":exc.code,"url":url}
            league_payloads[league]={"teams":{},"team_urls":{},"team_hashes":{},
                                     "feed_status":feed_status,"team_status":{"league_feed":feed_status}}
        except (URLError,TimeoutError,ValueError) as exc:
            feed_status={"status":"FETCH_ERROR","error":f"{type(exc).__name__}: {exc}"[:250],"url":url}
            league_payloads[league]={"teams":{},"team_urls":{},"team_hashes":{},
                                     "feed_status":feed_status,"team_status":{"league_feed":feed_status}}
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
        league_status[league]=info.get("feed_status",{"status":"UNKNOWN"})
    summary={"schema":"espn-team-injury-feed-audit-v1","retrieved_at_utc":now,
             "league_status":league_status,"fixture_observations":len(rows),
             "policy":"Only explicit player injury records become observations. Empty, unsupported and failed team responses remain UNKNOWN."}
    (root/"normalized_data"/"espn_injury_feed_audit.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(summary,ensure_ascii=False))
    return 0

if __name__=="__main__":
    raise SystemExit(main())
