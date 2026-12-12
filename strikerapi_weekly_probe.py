#!/usr/bin/env python3
"""Credit-capped five-league StrikerAPI coverage probe. Raw data is ephemeral."""
import argparse, json, os
from datetime import datetime, timezone
from pathlib import Path
from strikerapi_collector import post, persist, utc_now

LEAGUES = {"Premier League":"soccer","La Liga":"laliga","Bundesliga":"bundesliga","Serie A":"seriea","Ligue 1":"ligue1"}
COST = {"get_schedule":2,"get_data_status":1,"get_team_stats":5,"get_odds":5,"get_lineups":5}

def unwrap(payload):
    return payload.get("data",payload) if isinstance(payload,dict) else {}

def run(out,key,days,budget):
    if not 11 <= budget <= 125:
        raise ValueError("budget must be 11..125 credits to cover data status plus all five league schedules")
    root=Path(out); root.mkdir(parents=True,exist_ok=True)
    used=0; calls=[]; errors=[]; selected=[]
    def call(endpoint,params,identity):
        nonlocal used
        price=COST[endpoint]
        if used+price>budget: return None
        stamp=utc_now()
        try:
            payload,status,headers=post(endpoint,params,key)
            rec=persist(root,endpoint,identity,payload,status,headers)
            used+=price
            calls.append({"endpoint":endpoint,"identity":identity,"credits":price,"http_status":status,"sha256":rec["sha256"]})
            return payload
        except RuntimeError as exc:
            errors.append({"endpoint":endpoint,"identity":identity,"error":str(exc)})
            return None
    call("get_data_status",{},"datasets")
    schedules={}
    for label,slug in LEAGUES.items():
        payload=call("get_schedule",{"days":days,"league":slug},slug)
        data=unwrap(payload) if payload is not None else {}
        games=data.get("games",[]) if isinstance(data,dict) else []
        now=datetime.now(timezone.utc); upcoming=[]
        for g in games:
            h=g.get("home") or {}; a=g.get("away") or {}
            try: kickoff=datetime.fromisoformat(g["starts_at"].replace("Z","+00:00"))
            except (KeyError,ValueError,TypeError): continue
            if kickoff>now and g.get("game_id") and h.get("team_id") and a.get("team_id"):
                upcoming.append((kickoff,g))
        if upcoming:
            kickoff,g=sorted(upcoming,key=lambda x:x[0])[0]
            selected.append((label,slug,kickoff,g))
    team_seen=set(); xg_coverage=[]
    for label,slug,kickoff,g in selected:
        for side in ("home","away"):
            team=(g.get(side) or {}).get("team_id")
            if not team or (slug,str(team)) in team_seen: continue
            team_seen.add((slug,str(team)))
            venue="home" if side=="home" else "away"
            payload=call("get_team_stats",{"team":str(team),"league":slug,"last":5,"venue":venue},f"{slug}_{team}_{venue}_last5")
            data=unwrap(payload) if payload is not None else {}
            rows=data.get("teams",[]) if isinstance(data,dict) else []
            row=rows[0] if rows else {}
            xg_coverage.append({"league":label,"team_id":str(team),"venue":venue,
                                "xg_for_present":row.get("xg_for") is not None,
                                "xg_against_present":row.get("xg_against") is not None,
                                "games":row.get("games")})
        game_id=str(g["game_id"])
        call("get_odds",{"game_id":game_id,"league":slug},game_id)
        if 0 <= (kickoff-datetime.now(timezone.utc)).total_seconds() <= 86400:
            call("get_lineups",{"game_id":game_id,"league":slug},game_id)
    result={"schema":"strikerapi-five-league-probe-v1","created_at_utc":utc_now(),
        "budget_credits":budget,"estimated_credits_used":used,"remaining_run_budget":budget-used,
        "selected_matches":[{"league":label,"game_id":str(g["game_id"]),"kickoff_utc":kickoff.isoformat(),
            "home":(g.get("home") or {}).get("name"),"away":(g.get("away") or {}).get("name")}
            for label,slug,kickoff,g in selected],
        "team_xg_coverage":xg_coverage,"calls":calls,"errors":errors,
        "raw_payloads_committed":False,"note":"This is a provider coverage probe, not model-ready normalized data."}
    (root/"summary.json").write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(result,ensure_ascii=False))
    return result

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--days",type=int,default=7); p.add_argument("--max-credits",type=int,default=110)
    p.add_argument("--out",default="strikerapi_probe")
    a=p.parse_args()
    if not 1<=a.days<=14: p.error("--days must be 1..14")
    if not 11<=a.max_credits<=125: p.error("--max-credits must be 11..125 to query data status and all five league schedules")
    key=os.environ.get("STRIKERAPI_API_KEY")
    if not key: p.error("STRIKERAPI_API_KEY secret is required")
    run(a.out,key,a.days,a.max_credits)
if __name__=="__main__": main()
