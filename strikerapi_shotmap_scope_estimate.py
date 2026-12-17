#!/usr/bin/env python3
"""Estimate StrikerAPI whole-league by-match shot-map coverage without spending credits."""
from __future__ import annotations

import argparse
import json
import os

from strikerapi_collector import post

LEAGUE_SLUGS = {
    "Premier League": "soccer",
    "La Liga": "laliga",
    "Bundesliga": "bundesliga",
    "Serie A": "seriea",
    "Ligue 1": "ligue1",
}


def summarize(payload):
    data=payload.get("data",payload) if isinstance(payload,dict) else {}
    if not isinstance(data,dict): data={}
    rows=data.get("by_match")
    if not isinstance(rows,list): rows=data.get("matches")
    if not isinstance(rows,list): rows=data.get("rows")
    shots=data.get("shots")
    if isinstance(rows,list):
        games={str(x.get("game_id")) for x in rows if isinstance(x,dict) and x.get("game_id") is not None}
        teams={str(x.get("team_id")) for x in rows if isinstance(x,dict) and x.get("team_id") is not None}
        return {
            "response_keys":sorted(data.keys()),"by_match_rows":len(rows),
            "distinct_games":len(games),"distinct_teams":len(teams),
            "coverage_only":True,"pit_xg_values":0,
            "estimate_only_response":False,
        }
    if isinstance(shots,list):
        games={str(x.get("game_id")) for x in shots if isinstance(x,dict) and x.get("game_id") is not None}
        teams={str(x.get("team_id")) for x in shots if isinstance(x,dict) and x.get("team_id") is not None}
        pit=sum(1 for x in shots if isinstance(x,dict) and isinstance(x.get("xg_point_in_time"),(int,float)) and not isinstance(x.get("xg_point_in_time"),bool))
        dates=[str(x.get("date")) for x in shots if isinstance(x,dict) and x.get("date")]
        return {
            "response_keys":sorted(data.keys()),"shots_returned":len(shots),
            "distinct_games":len(games),"distinct_teams":len(teams),
            "pit_xg_values":pit,"date_min":min(dates) if dates else None,
            "date_max":max(dates) if dates else None,
            "model_version":data.get("model_version"),
            "shot_coverage":data.get("shot_coverage"),
            "coverage_only":False,"estimate_only_response":False,
        }
    return {
        "response_keys":sorted(data.keys()),
        "estimated_credits":data.get("estimated_credits",data.get("credits")),
        "estimate_only_response":True,"coverage_only":True,
        "pit_xg_values":0,
    }


def probe(api_key,league="Bundesliga",season=2026,caller=post):
    if not api_key: raise ValueError("STRIKERAPI_API_KEY is required")
    if league not in LEAGUE_SLUGS: raise ValueError(f"Unsupported league: {league}")
    params={"league":LEAGUE_SLUGS[league],"season":season,"by_match":True,"estimate_only":True}
    payload,status,headers=caller("get_shot_map",params,api_key)
    if status!=200: raise RuntimeError(f"HTTP_{status}_{league}")
    result={
        "league":league,"season":season,"request_params":params,
        "request_scope":"whole_league_by_match_no_team_filter",
        "credits_remaining_header":next((v for k,v in (headers or {}).items()
            if str(k).lower() in ("x-credits-remaining","credits-remaining","x-credit-balance")),None),
        **summarize(payload),"raw_payload_logged":False,
        "note":"by_match returns match/team shot-coverage rows and game IDs, not shot-level xG values. estimate_only does not collect or persist match data.",
    }
    return result


def probe_all(api_key,season=2026,caller=post):
    results=[];errors=[]
    for league in LEAGUE_SLUGS:
        try: results.append(probe(api_key,league,season,caller))
        except Exception as exc: errors.append({"league":league,"error":str(exc)[:240]})
    summary={"schema":"strikerapi-whole-league-by-match-estimate-v2","season":season,
             "leagues":results,"errors":errors,"provider_calls":len(results)+len(errors),
             "credits_spent":0,"raw_payloads_logged":False}
    print(json.dumps(summary,ensure_ascii=False))
    return summary


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--league",choices=LEAGUE_SLUGS,default="Bundesliga")
    p.add_argument("--season",type=int,default=2026)
    p.add_argument("--all-leagues",action="store_true")
    a=p.parse_args()
    key=os.environ.get("STRIKERAPI_API_KEY","")
    if a.all_leagues: probe_all(key,a.season)
    else: print(json.dumps(probe(key,a.league,a.season),ensure_ascii=False))


if __name__=="__main__": main()
