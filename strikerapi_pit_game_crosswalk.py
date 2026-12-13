#!/usr/bin/env python3
"""Build a strict league-stage StrikerAPI game list for recent venue-specific team history.

Input target fixtures CSV: date,league,home_team,away_team.
One list_games(stage=league,status=final) call per league; exact normalized team-name matches only.
Output pit_games.csv can be passed to strikerapi_pit_xg_collector.py.
"""
from __future__ import annotations
import argparse,csv,hashlib,json,os,re,unicodedata
from collections import defaultdict
from datetime import date,datetime,timezone
from pathlib import Path
from strikerapi_collector import post,provider_league_slug,utc_now

COST_PER_LEAGUE=2
LEAGUES=("Premier League","La Liga","Bundesliga","Serie A","Ligue 1")

def norm(v):
    s=unicodedata.normalize("NFKD",str(v or ""))
    s="".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+"," ",s.casefold()).strip()

def read_targets(path):
    with open(path,encoding="utf-8-sig",newline="") as f:
        reader=csv.DictReader(f);rows=list(reader);fields=set(reader.fieldnames or [])
    need={"date","league","home_team","away_team"}
    if not rows or not need.issubset(fields):raise ValueError(f"target CSV requires {sorted(need)}")
    for r in rows:
        if r["league"] not in LEAGUES:raise ValueError(f"unsupported league {r['league']}")
        date.fromisoformat(r["date"][:10])
        if not r["home_team"].strip() or not r["away_team"].strip():raise ValueError("blank target team")
    return rows

def build(targets,out,key,last=4,max_credits=10,from_date=None,to_date=None):
    if not 1<=last<=5:raise ValueError("last must be 1..5")
    if max_credits<10:raise ValueError("five league list_games calls require 10 credits")
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    by_league=defaultdict(list)
    for r in targets:by_league[r["league"]].append(r)
    selected={};manifests=[];errors=[];provider_results={}
    for league,rows in by_league.items():
        if len(manifests)*COST_PER_LEAGUE+COST_PER_LEAGUE>max_credits:
            errors.append({"league":league,"error":"CREDIT_BUDGET_EXHAUSTED"});continue
        params={"league":provider_league_slug(league),"stage":"league","status":"final","limit":200}
        if from_date:params["from"]=from_date
        if to_date:params["to"]=to_date
        try:
            retrieved_at=utc_now()
            payload,status,headers=post("list_games",params,key)
            data=payload.get("data",payload) if isinstance(payload,dict) else {}
            games=data.get("games") if isinstance(data,dict) else None
            if not isinstance(games,list):raise ValueError("Expected data.games list")
            raw=json.dumps(payload,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()
            digest=hashlib.sha256(raw).hexdigest()
            manifests.append({"league":league,"params":params,"http_status":status,"games_returned":len(games),"retrieved_at_utc":retrieved_at,"sha256":digest})
            for g in games:
                h=g.get("home") or {};a=g.get("away") or {}
                hs=h.get("score");ascore=a.get("score")
                gid=str(g.get("game_id") or "")
                kickoff=g.get("starts_at")
                try:
                    parsed=datetime.fromisoformat(str(kickoff).replace("Z","+00:00"))
                    if parsed.tzinfo is None: continue
                except (TypeError,ValueError):
                    continue
                if (g.get("status")!="final" or not gid or not h.get("name") or not a.get("name")
                    or isinstance(hs,bool) or not isinstance(hs,(int,float))
                    or isinstance(ascore,bool) or not isinstance(ascore,(int,float))):
                    continue
                provider_results[gid]={"game_id":gid,"league":league,"stage":"league",
                    "kickoff_utc":parsed.astimezone(timezone.utc).isoformat().replace("+00:00","Z"),
                    "home_team":str(h["name"]),"away_team":str(a["name"]),
                    "home_team_id":str(h.get("team_id") or ""),"away_team_id":str(a.get("team_id") or ""),
                    "home_goals":int(hs),"away_goals":int(ascore),"status":"final",
                    "retrieved_at_utc":retrieved_at,"source_response_sha256":digest}
        except (RuntimeError,ValueError) as exc:
            errors.append({"league":league,"error":str(exc)});continue
        for target in rows:
            # Select the home team's most recent home league matches and away team's most recent away league matches.
            target_day=date.fromisoformat(target["date"][:10])
            def strictly_pre_target(g):
                # Match the model's chronology rule: exclude same-day and future games.
                try:
                    stamp=datetime.fromisoformat(str(g.get("starts_at","")).replace("Z","+00:00"))
                    if stamp.tzinfo is None:return False
                    return stamp.astimezone(timezone.utc).date()<target_day
                except (TypeError,ValueError):
                    return False
            home_matches=[g for g in games if norm((g.get("home") or {}).get("name"))==norm(target["home_team"]) and g.get("status")=="final" and strictly_pre_target(g)]
            away_matches=[g for g in games if norm((g.get("away") or {}).get("name"))==norm(target["away_team"]) and g.get("status")=="final" and strictly_pre_target(g)]
            home_matches=sorted(home_matches,key=lambda g:g.get("starts_at") or "",reverse=True)[:last]
            away_matches=sorted(away_matches,key=lambda g:g.get("starts_at") or "",reverse=True)[:last]
            if len(home_matches)<3 or len(away_matches)<3:
                errors.append({"league":league,"target":f'{target["home_team"]} vs {target["away_team"]}',
                    "error":"INSUFFICIENT_EXACT_VENUE_HISTORY","home_games":len(home_matches),"away_games":len(away_matches)})
            for g in home_matches+away_matches:
                gid=str(g.get("game_id") or "")
                if not gid:continue
                h=g.get("home") or {};a=g.get("away") or {}
                if not all((h.get("team_id"),a.get("team_id"),h.get("name"),a.get("name"),g.get("starts_at"))):continue
                selected[gid]={"game_id":gid,"league":league,"stage":"league",
                    "kickoff_utc":g["starts_at"],"home_team":h["name"],"away_team":a["name"],
                    "home_team_id":str(h["team_id"]),"away_team_id":str(a["team_id"])}
    fields=["game_id","league","stage","kickoff_utc","home_team","away_team","home_team_id","away_team_id"]
    with (out/"pit_games.csv").open("w",encoding="utf-8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader()
        for row in sorted(selected.values(),key=lambda x:(x["league"],x["kickoff_utc"],x["game_id"])):w.writerow(row)
    result_fields=["game_id","league","stage","kickoff_utc","home_team","away_team","home_team_id","away_team_id","home_goals","away_goals","status","retrieved_at_utc","source_response_sha256"]
    with (out/"provider_results.csv").open("w",encoding="utf-8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=result_fields);w.writeheader()
        for row in sorted(provider_results.values(),key=lambda x:(x["league"],x["kickoff_utc"],x["game_id"])):w.writerow(row)
    result={"schema":"strikerapi-pit-game-crosswalk-v1","created_at_utc":utc_now(),
        "target_fixtures":len(targets),"league_queries":len(manifests),"estimated_credits_used":len(manifests)*COST_PER_LEAGUE,
        "unique_pit_games":len(selected),"provider_results_rows":len(provider_results),"last_venue_matches_requested":last,
        "queries":manifests,"errors":errors,"output":"pit_games.csv","provider_results_output":"provider_results.csv",
        "policy":"Exact normalized team-name match only; no aliases or fuzzy matches; league stage only; strictly earlier UTC calendar dates than each target fixture; duplicate game IDs deduplicated."}
    (out/"summary.json").write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
    return result

def main():
    p=argparse.ArgumentParser();p.add_argument("--targets",required=True);p.add_argument("--out",default="strikerapi_pit_crosswalk")
    p.add_argument("--last",type=int,default=4);p.add_argument("--max-credits",type=int,default=10)
    p.add_argument("--from-date");p.add_argument("--to-date")
    a=p.parse_args();key=os.environ.get("STRIKERAPI_API_KEY")
    if not key:p.error("STRIKERAPI_API_KEY is required")
    print(json.dumps(build(read_targets(a.targets),a.out,key,a.last,a.max_credits,a.from_date,a.to_date),ensure_ascii=False,indent=2))
if __name__=="__main__":main()
