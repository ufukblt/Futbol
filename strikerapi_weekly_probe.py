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
    used=0; calls=[]; errors=[]; budget_skips=[]; data_shape_errors=[]; selected=[]; snapshots={}; team_strength=[]
    def call(endpoint,params,identity):
        nonlocal used
        price=COST[endpoint]
        if used+price>budget:
            budget_skips.append({"endpoint":endpoint,"identity":identity,"credits_required":price,"remaining":budget-used})
            return None
        stamp=utc_now()
        try:
            payload,status,headers=post(endpoint,params,key)
            rec=persist(root,endpoint,identity,payload,status,headers)
            used+=price
            calls.append({"endpoint":endpoint,"identity":identity,"credits":price,"http_status":status,"sha256":rec["sha256"]})
            snapshots[(endpoint,identity)]={"sha256":rec["sha256"],"retrieved_at_utc":rec["retrieved_at_utc"]}
            return payload
        except RuntimeError as exc:
            errors.append({"endpoint":endpoint,"identity":identity,"error":str(exc)})
            return None
    call("get_data_status",{},"datasets")
    schedules={}
    for label,slug in LEAGUES.items():
        payload=call("get_schedule",{"days":days,"league":slug},slug)
        data=unwrap(payload) if payload is not None else {}
        games=data.get("games") if isinstance(data,dict) else None
        if payload is not None and not isinstance(games,list):
            data_shape_errors.append({"endpoint":"get_schedule","identity":slug,"error":"Expected data.games to be a list","top_level_keys":sorted(data.keys()) if isinstance(data,dict) else []})
            games=[]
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
            rows=data.get("teams") if isinstance(data,dict) else None
            row={}
            shape_error=None
            if payload is not None and (not isinstance(rows,list) or not rows or not isinstance(rows[0],dict)):
                shape_error="Expected non-empty data.teams list containing an object"
                data_shape_errors.append({"endpoint":"get_team_stats","identity":f"{slug}_{team}_{venue}","error":shape_error,"top_level_keys":sorted(data.keys()) if isinstance(data,dict) else []})
            elif isinstance(rows,list) and rows:
                matches=[candidate for candidate in rows if str(candidate.get("team_id"))==str(team)]
                if len(matches)!=1:
                    shape_error="Expected exactly one team row matching requested team_id"
                    data_shape_errors.append({"endpoint":"get_team_stats","identity":f"{slug}_{team}_{venue}","error":shape_error,
                                              "returned_team_ids":[str(x.get("team_id")) for x in rows]})
                else:
                    row=matches[0]
                    for field in ("xg_for","xg_against"):
                        value=row.get(field)
                        if value is not None and (isinstance(value,bool) or not isinstance(value,(int,float))):
                            shape_error=f"{field} must be numeric or null"
                            data_shape_errors.append({"endpoint":"get_team_stats","identity":f"{slug}_{team}_{venue}","error":shape_error})
                            row={}
                            break
            xg_coverage.append({"league":label,"team_id":str(team),"venue":venue,
                                "xg_for_present":row.get("xg_for") is not None,
                                "xg_against_present":row.get("xg_against") is not None,
                                "games":row.get("games"),"data_shape_error":shape_error})
            if row and shape_error is None:
                snap=snapshots.get(("get_team_stats",f"{slug}_{team}_{venue}_last5"),{})
                team_strength.append({"league":label,"team":(g.get(side) or {}).get("name"),"team_id":str(team),
                    "venue":venue,"xg_for":row.get("xg_for"),"xg_against":row.get("xg_against"),
                    "games":row.get("games"),"fixture_game_id":str(g["game_id"]),
                    "observed_at_utc":snap.get("retrieved_at_utc"),"source_snapshot_sha256":snap.get("sha256")})
        game_id=str(g["game_id"])
        call("get_odds",{"game_id":game_id,"league":slug},game_id)
        if 0 <= (kickoff-datetime.now(timezone.utc)).total_seconds() <= 86400:
            call("get_lineups",{"game_id":game_id,"league":slug},game_id)
    result={"schema":"strikerapi-five-league-probe-v1","created_at_utc":utc_now(),
        "budget_credits":budget,"estimated_credits_used":used,"remaining_run_budget":budget-used,
        "selected_matches":[{"league":label,"game_id":str(g["game_id"]),"kickoff_utc":kickoff.isoformat(),
            "home":(g.get("home") or {}).get("name"),"away":(g.get("away") or {}).get("name"),
            "home_team_id":str((g.get("home") or {}).get("team_id")),"away_team_id":str((g.get("away") or {}).get("team_id"))}
            for label,slug,kickoff,g in selected],
        "team_xg_coverage":xg_coverage,"team_strength":team_strength,"calls":calls,"errors":errors,
        "data_shape_errors":data_shape_errors,"budget_skips":budget_skips,
        "raw_payloads_committed":False,"note":"Sanitized team-level last-five xG inputs; not match-level xG."}
    (root/"summary.json").write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
    (root/"model_inputs.json").write_text(json.dumps({"schema":"strikerapi-team-strength-input-v1","created_at_utc":result["created_at_utc"],"source":"strikerapi","competition_scope":"league_and_cup_unfiltered","team_strength":team_strength,"selected_matches":result["selected_matches"],"note":result["note"]},ensure_ascii=False,indent=2),encoding="utf-8")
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
