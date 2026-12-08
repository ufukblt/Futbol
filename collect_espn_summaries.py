#!/usr/bin/env python3
"""Fetch ESPN event summaries for upcoming fixtures and audit available sections.
Only raw provider responses and section-presence metadata are stored; no lineup is inferred.
"""
from __future__ import annotations
import hashlib, json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT=Path(__file__).resolve().parent
SCOREBOARD=ROOT/"espn_snapshots"/"latest.json"
OUT=ROOT/"espn_summary_snapshots"
WINDOW_HOURS=72

def fetch_json(url):
    req=Request(url,headers={"User-Agent":"Mozilla/5.0 FutbolModel/1.0","Accept":"application/json"})
    with urlopen(req,timeout=30) as response:
        if response.status!=200: raise RuntimeError(f"HTTP {response.status}")
        raw=response.read()
    return raw,json.loads(raw.decode("utf-8"))

def main():
    now=datetime.now(timezone.utc)
    if not SCOREBOARD.exists():
        print(json.dumps({"status":"BLOCKED","reason":"ESPN scoreboard latest.json missing"}))
        return 2
    board=json.loads(SCOREBOARD.read_text(encoding="utf-8"))
    events=[]
    for e in board.get("events",[]):
        if not e.get("event_id") or not e.get("kickoff_utc"): continue
        try: kick=datetime.fromisoformat(e["kickoff_utc"].replace("Z","+00:00")).astimezone(timezone.utc)
        except Exception: continue
        if now-timedelta(hours=3)<=kick<=now+timedelta(hours=WINDOW_HOURS):
            events.append((e,kick))
    stamp=now.strftime("%Y%m%dT%H%M%SZ")
    folder=OUT/stamp
    folder.mkdir(parents=True,exist_ok=False)
    records=[]
    for e,kick in events:
        league_slug=e.get("league_slug")
        event_id=str(e["event_id"])
        url=f"https://site.api.espn.com/apis/site/v2/sports/soccer/{league_slug}/summary?{urlencode({'event':event_id})}"
        rec={"league":e.get("league"),"league_slug":league_slug,"event_id":event_id,
             "kickoff_utc":kick.isoformat(),"retrieved_at_utc":now.isoformat(),"url":url,"status":"UNAVAILABLE"}
        try:
            raw,data=fetch_json(url)
            if not isinstance(data,dict): raise ValueError("summary response is not an object")
            filename=f"{league_slug.replace('.','_')}_{event_id}.json"
            (folder/filename).write_bytes(raw)
            keys=sorted(data.keys())
            # Section presence only: provider-native sections are not assumed to mean confirmed XI.
            rec.update({"status":"FETCHED","file":filename,"bytes":len(raw),
                        "sha256":hashlib.sha256(raw).hexdigest(),"top_level_sections":keys,
                        "has_header":isinstance(data.get("header"),dict),
                        "has_boxscore":bool(data.get("boxscore")),
                        "has_rosters":bool(data.get("rosters")),
                        "has_injuries":bool(data.get("injuries")),
                        "has_plays":bool(data.get("plays"))})
        except Exception as exc:
            rec["error"]=f"{type(exc).__name__}: {exc}"[:400]
        records.append(rec)
    manifest={"schema":"espn-event-summary-audit-v1","created_at_utc":now.isoformat(),
              "source":"ESPN public soccer event summary","scoreboard_snapshot_utc":board.get("created_at_utc"),
              "window_hours":WINDOW_HOURS,"counts":{"events_selected":len(events),
              "fetched":sum(x["status"]=="FETCHED" for x in records),
              "unavailable":sum(x["status"]=="UNAVAILABLE" for x in records)},
              "records":records,
              "policy":"Raw summary retained. Section presence is not proof of a confirmed starting XI or reliable injury status. Inspect source timestamps and event-specific content before model use."}
    (folder/"manifest.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding="utf-8")
    OUT.mkdir(exist_ok=True)
    (OUT/"latest.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(manifest["counts"],ensure_ascii=False))
    return 0 if not events or manifest["counts"]["fetched"] else 2

if __name__=="__main__": raise SystemExit(main())
