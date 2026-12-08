#!/usr/bin/env python3
"""Keyless ESPN scoreboard mirror for five major European leagues.
Stores raw JSON and a conservative normalized fixture index.
No xG, lineups, injuries or odds are inferred from scoreboard data.
"""
from __future__ import annotations
import hashlib, json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "espn_snapshots"
LEAGUES = {"Premier League":"eng.1","La Liga":"esp.1","Bundesliga":"ger.1","Serie A":"ita.1","Ligue 1":"fra.1"}
DAYS_AHEAD = 14

def fetch_json(url: str) -> bytes:
    req = Request(url, headers={"User-Agent":"Mozilla/5.0 FutbolModel/1.0","Accept":"application/json"})
    with urlopen(req, timeout=30) as response:
        if response.status != 200: raise RuntimeError(f"HTTP {response.status}")
        payload = response.read()
    json.loads(payload.decode("utf-8"))
    return payload

def normalize_event(event: dict, league: str, slug: str) -> dict:
    comp = (event.get("competitions") or [{}])[0]
    teams = []
    for c in comp.get("competitors", []) or []:
        team = c.get("team") or {}
        teams.append({"home_away":c.get("homeAway"),"team_id":team.get("id"),
                      "team":team.get("displayName") or team.get("name"),
                      "score":c.get("score")})
    status = ((event.get("status") or {}).get("type") or {})
    return {"source":"ESPN","league":league,"league_slug":slug,
            "event_id":event.get("id"),"event_name":event.get("name"),
            "kickoff_utc":event.get("date"),"status_name":status.get("name"),
            "status_state":status.get("state"),"completed":status.get("completed"),
            "teams":teams}

def main() -> int:
    now=datetime.now(timezone.utc)
    stamp=now.strftime("%Y%m%dT%H%M%SZ")
    folder=OUT/stamp
    folder.mkdir(parents=True,exist_ok=False)
    normalized=[]; records=[]
    for day_offset in range(DAYS_AHEAD+1):
        day=(now+timedelta(days=day_offset)).strftime("%Y%m%d")
        for league,slug in LEAGUES.items():
            url=f"https://site.api.espn.com/apis/site/v2/sports/soccer/{slug}/scoreboard?{urlencode({'dates':day,'limit':500})}"
            rec={"league":league,"slug":slug,"date":day,"url":url,"retrieved_at_utc":now.isoformat(),"status":"UNAVAILABLE"}
            try:
                payload=fetch_json(url)
                data=json.loads(payload.decode("utf-8"))
                events=data.get("events")
                if not isinstance(events,list): raise ValueError("events array missing")
                name=f"{slug.replace('.','_')}_{day}.json"
                (folder/name).write_bytes(payload)
                rec.update({"status":"FETCHED","file":name,"event_count":len(events),
                            "bytes":len(payload),"sha256":hashlib.sha256(payload).hexdigest()})
                normalized.extend(normalize_event(e,league,slug) for e in events if isinstance(e,dict))
            except Exception as exc:
                rec["error"]=f"{type(exc).__name__}: {exc}"[:400]
            records.append(rec)
    manifest={"schema":"futbol-espn-scoreboard-v1","created_at_utc":now.isoformat(),
      "source":"ESPN public site scoreboard API","season":"2026/27",
      "coverage":{"leagues":list(LEAGUES),"date_window_days_including_today":DAYS_AHEAD+1},
      "counts":{"requests_expected":len(records),"requests_fetched":sum(r["status"]=="FETCHED" for r in records),
                "events":len(normalized)},
      "records":records,"events":normalized,
      "excluded_fields":["xG","confirmed_lineups","injuries","suspensions","odds"],
      "policy":"Only values present in the source response are stored. Missing values remain null. Scoreboard response is not proof of a confirmed lineup."}
    (folder/"manifest.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding="utf-8")
    OUT.mkdir(exist_ok=True)
    (OUT/"latest.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(manifest["counts"],ensure_ascii=False))
    return 0 if manifest["counts"]["requests_fetched"] else 2

if __name__=="__main__": raise SystemExit(main())
