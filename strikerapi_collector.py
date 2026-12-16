#!/usr/bin/env python3
"""StrikerAPI low-credit sampler. Source IDs remain separate from PitchAPI IDs."""
from __future__ import annotations
import argparse, csv, hashlib, json, os, time
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

BASE = "https://mcp.strikerapi.com/v1"
COSTS = {"get_odds": 5, "get_lineups": 5, "get_line_movement": 10, "get_availability": 5, "get_squad": 2, "get_team_stats": 5, "get_shot_map": 10, "get_data_status": 1, "list_games": 2}

def utc_now():
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")

def post(endpoint, params, api_key, timeout=30):
    body = json.dumps(params).encode()
    req = Request(f"{BASE}/{endpoint}", data=body, method="POST",
                  headers={"x-api-key": api_key, "Content-Type": "application/json", "Accept": "application/json"})
    try:
        with urlopen(req, timeout=timeout) as response:
            raw=response.read()
            return json.loads(raw.decode("utf-8")), response.status, dict(response.headers)
    except HTTPError as exc:
        detail=exc.read().decode("utf-8","replace")
        raise RuntimeError(f"HTTP_{exc.code}: {detail[:800]}") from exc
    except (URLError, TimeoutError) as exc:
        raise RuntimeError(f"NETWORK_ERROR: {exc}") from exc

def persist(root, endpoint, identity, payload, status, headers):
    raw=json.dumps(payload,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()
    digest=hashlib.sha256(raw).hexdigest()
    safe=f"{endpoint}__{identity}".replace("/","_").replace(":","_")
    path=root/"raw"/f"{safe}.json"
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_bytes(raw)
    return {"source":"strikerapi","endpoint":endpoint,"identity":identity,"path":str(path),
            "retrieved_at_utc":utc_now(),"http_status":status,"sha256":digest,"bytes":len(raw),
            "quota_headers":{k:v for k,v in headers.items() if "credit" in k.lower() or "rate" in k.lower()}}

def provider_league_slug(value):
    key=str(value or "").strip().casefold()
    aliases={"premier league":"soccer","epl":"soccer","english premier league":"soccer",
             "la liga":"laliga","laliga":"laliga","bundesliga":"bundesliga",
             "serie a":"seriea","serie a tim":"seriea","ligue 1":"ligue1","ligue 1 uber eats":"ligue1"}
    return aliases.get(key,key.replace(" ",""))

def read_games(path):
    with open(path,encoding="utf-8-sig",newline="") as f:
        rows=list(csv.DictReader(f))
    required={"game_id","league"}
    if not rows or not required.issubset(rows[0]):
        raise ValueError("CSV must include game_id,league; optional home_team,away_team,home_team_id,away_team_id.")
    return rows

def collect(csv_path,out,api_key,max_credits,include_movement,include_lineups,include_availability,delay, include_team_stats=False, include_shot_map=False, season=None, last=5, include_data_status=False, include_squad=False):
    rows=read_games(csv_path)
    out=Path(out); out.mkdir(parents=True,exist_ok=True)
    manifest={"schema":"strikerapi-sampled-snapshot-v1","created_at_utc":utc_now(),
              "budget_credits":max_credits,"estimated_credits_used":0,"records":[],"errors":[],
              "availability_semantics":"StrikerAPI get_availability reports recent matchday-squad absence and likely red-card suspension only; it explicitly does not provide injury reports. Never map absent to injured.",
              "lineup_semantics":"get_lineups returns the announced team sheet, usually about one hour before kickoff; it is confirmed XI, not a probable-XI forecast.",
              "squad_semantics":"get_squad returns registered players, not proof of fitness or match availability."}
    calls=[]
    team_stats_seen=set()
    availability_seen=set()
    squad_seen=set()
    if include_data_status:
        calls.append(("get_data_status",{}, "all_datasets"))
    for row in rows:
        gid=row["game_id"].strip(); raw_league=row["league"].strip()
        league=provider_league_slug(raw_league)
        if not gid or not league: continue
        calls.append(("get_odds",{"game_id":gid,"league":league},gid))
        if include_lineups:
            calls.append(("get_lineups",{"game_id":gid,"league":league},gid))
        if include_movement:
            calls.append(("get_line_movement",{"game_id":gid,"league":league},gid))
        for side in ("home","away"):
            team=(row.get(f"{side}_team_id") or row.get(f"{side}_team") or "").strip()
            team_key=(league,team)
            if team and include_availability and team_key not in availability_seen:
                calls.append(("get_availability",{"team":team,"league":league,"absent_only":False},f"{league}_{team}"))
                availability_seen.add(team_key)
            if team and include_squad and team_key not in squad_seen:
                calls.append(("get_squad",{"team":team,"league":league},f"{league}_{team}"))
                squad_seen.add(team_key)
        if include_team_stats:
            for side in ("home","away"):
                team=(row.get(f"{side}_team_id") or row.get(f"{side}_team") or "").strip()
                if team:
                    params={"team":team,"league":league,"last":last}
                    if season is not None: params["season"]=season
                    stats_key=(league,team,last,season)
                    if stats_key not in team_stats_seen:
                        calls.append(("get_team_stats",params,f"{league}_{team}_last{last}"))
                        team_stats_seen.add(stats_key)
        if include_shot_map:
            calls.append(("get_shot_map",{"game_id":gid,"league":league,"include_shots":True},gid))
    for endpoint,params,identity in calls:
        cost=COSTS[endpoint]
        if manifest["estimated_credits_used"]+cost>max_credits:
            manifest["budget_stop"]={"endpoint":endpoint,"identity":identity,"cost":cost}
            break
        stamp=utc_now()
        try:
            payload,status,headers=post(endpoint,params,api_key)
            rec=persist(out,endpoint,identity,payload,status,headers)
            rec["request_params"]=params
            rec["request_started_at_utc"]=stamp
            manifest["records"].append(rec)
            manifest["estimated_credits_used"]+=cost
        except RuntimeError as exc:
            manifest["errors"].append({"endpoint":endpoint,"identity":identity,"request_params":params,
                                       "retrieved_at_utc":stamp,"error":str(exc)})
            if "HTTP_401" in str(exc) or "HTTP_403" in str(exc):
                manifest["stopped_on_auth_error"]=True
                break
        time.sleep(max(0,delay))
    manifest["completed_at_utc"]=utc_now()
    manifest["manifest_sha256_input_note"]="Each raw response is individually SHA-256 hashed; manifest records are not rewritten into model data."
    (out/"manifest.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({"records":len(manifest["records"]),"errors":len(manifest["errors"]),
                      "estimated_credits_used":manifest["estimated_credits_used"],
                      "budget_credits":max_credits,"manifest":str(out/"manifest.json")},ensure_ascii=False))
    return manifest

def collect_date(day,out,api_key,max_credits=10):
    if max_credits < 10:
        raise ValueError("A date-wide odds request costs 10 credits; budget must be >=10.")
    stamp=utc_now()
    payload,status,headers=post("get_odds",{"date":day,"league":"soccer"},api_key)
    out=Path(out); out.mkdir(parents=True,exist_ok=True)
    rec=persist(out,"get_odds_date",day,payload,status,headers)
    rec["request_params"]={"date":day,"league":"soccer"}
    rec["request_started_at_utc"]=stamp
    manifest={"schema":"strikerapi-date-odds-snapshot-v1","created_at_utc":utc_now(),
              "date_utc":day,"estimated_credits_used":10,"budget_credits":max_credits,
              "records":[rec],"errors":[],
              "warning":"One date-wide odds snapshot; it is not an hourly movement series. Do not infer opening odds from a single capture."}
    (out/"manifest.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({"records":1,"estimated_credits_used":10,"date":day,"manifest":str(out/"manifest.json")},ensure_ascii=False))
    return manifest

def main():
    p=argparse.ArgumentParser()
    group=p.add_mutually_exclusive_group(required=True)
    group.add_argument("--games",help="CSV with game_id,league and optional team ids")
    group.add_argument("--date",help="One UTC date; one league-wide odds call (10 credits)")
    p.add_argument("--out",default="strikerapi_snapshots")
    p.add_argument("--max-credits",type=int,default=100,help="Hard per-run budget ceiling; never exceed.")
    p.add_argument("--include-movement",action="store_true")
    p.add_argument("--include-lineups",action="store_true")
    p.add_argument("--include-availability",action="store_true",help="Fetch recent-squad absence signals; not injury reports. Deduplicated per team/league.")
    p.add_argument("--include-squad",action="store_true",help="Fetch registered squads once per team/league; does not establish fitness.")
    p.add_argument("--include-team-stats",action="store_true",help="Fetch per-team recent xG/xGA; 5 credits per team.")
    p.add_argument("--include-shot-map",action="store_true",help="Fetch post-match shot-level xG; 10 credits per match.")
    p.add_argument("--include-data-status",action="store_true",help="Fetch provider freshness and known-gap status; 1 credit.")
    p.add_argument("--season",type=int,help="Season start year for get_team_stats.")
    p.add_argument("--last",type=int,default=5,help="Recent matches for team stats (default 5).")
    p.add_argument("--delay",type=float,default=0.25)
    a=p.parse_args()
    key=os.environ.get("STRIKERAPI_API_KEY")
    if not key: p.error("Set STRIKERAPI_API_KEY as an environment variable or GitHub Actions secret; never pass it on the command line.")
    if a.date:
        collect_date(a.date,a.out,key,a.max_credits)
    else:
        if a.max_credits<5: p.error("--max-credits must be at least 5")
        if a.last < 1 or a.last > 20: p.error("--last must be between 1 and 20")
        collect(a.games,a.out,key,a.max_credits,a.include_movement,a.include_lineups,a.include_availability,a.delay,
                a.include_team_stats,a.include_shot_map,a.season,a.last,a.include_data_status,a.include_squad)

if __name__=="__main__": main()
