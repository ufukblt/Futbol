#!/usr/bin/env python3
"""Private season-wide league shot-map collection for PIT-xG history."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path

from strikerapi_collector import post

LEAGUES = {
    "Bundesliga": "bundesliga",
    "Premier League": "soccer",
    "La Liga": "laliga",
    "Serie A": "seriea",
    "Ligue 1": "ligue1",
}
COSTS = {"get_data_status": 1, "get_shot_map": 10}


def canonical_payload(payload):
    raw=json.dumps(payload,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode("utf-8")
    return raw.decode("utf-8"),hashlib.sha256(raw).hexdigest(),len(raw)


def remaining_credits(headers):
    for key,value in (headers or {}).items():
        if str(key).lower() in ("x-credits-remaining","credits-remaining","x-credit-balance"):
            try: return int(value)
            except (TypeError,ValueError): return None
    return None


def shotmap_summary(payload):
    data=payload.get("data",payload) if isinstance(payload,dict) else {}
    shots=data.get("shots") if isinstance(data,dict) else None
    if not isinstance(shots,list):
        return {"response_keys":sorted(data.keys()) if isinstance(data,dict) else [],
                "shots_returned":0,"distinct_games":0,"distinct_teams":0,
                "pit_xg_nonnull":0,"pit_xg_null":0,"date_min":None,"date_max":None,
                "model_version":data.get("model_version") if isinstance(data,dict) else None,
                "shot_coverage":data.get("shot_coverage") if isinstance(data,dict) else None,
                "shots_total":data.get("shots_total") if isinstance(data,dict) else None,
                "is_capped":False,"has_shot_rows":False}
    games={str(x.get("game_id")) for x in shots if isinstance(x,dict) and x.get("game_id") is not None}
    teams={str(x.get("team_id")) for x in shots if isinstance(x,dict) and x.get("team_id") is not None}
    dates=[str(x.get("date")) for x in shots if isinstance(x,dict) and x.get("date")]
    pit=sum(1 for x in shots if isinstance(x,dict) and isinstance(x.get("xg_point_in_time"),(int,float)) and not isinstance(x.get("xg_point_in_time"),bool))
    return {
        "response_keys":sorted(data.keys()),"shots_returned":len(shots),
        "distinct_games":len(games),"distinct_teams":len(teams),
        "pit_xg_nonnull":pit,"pit_xg_null":len(shots)-pit,
        "date_min":min(dates) if dates else None,"date_max":max(dates) if dates else None,
        "model_version":data.get("model_version"),"shot_coverage":data.get("shot_coverage"),
        "shots_total":data.get("shots_total",data.get("total_shots")),
        "is_capped":len(shots)>=2000,"has_shot_rows":bool(shots),
    }


def collect(api_key,out:Path,max_credits=51,reserve_credits=8,season=2025,caller=post):
    if not api_key: raise ValueError("STRIKERAPI_API_KEY is required")
    out.mkdir(parents=True,exist_ok=True)
    snapshots=[];league_stats={};errors=[];spent=0;remaining=None;stop_reason=None

    def call(endpoint,league,identity,params):
        nonlocal spent,remaining,stop_reason
        cost=COSTS[endpoint]
        if spent+cost>max_credits:
            stop_reason="PER_RUN_CREDIT_CAP";return None
        if remaining is not None and remaining-cost<reserve_credits:
            stop_reason="PIT_CREDIT_RESERVE_PROTECTED";return None
        stamp=datetime.now(timezone.utc).isoformat().replace("+00:00","Z")
        try:
            payload,status,headers=caller(endpoint,params,api_key)
        except RuntimeError as exc:
            errors.append({"endpoint":endpoint,"league":league,"error":str(exc)[:300]})
            stop_reason="API_CALL_FAILED";return None
        if status!=200:
            errors.append({"endpoint":endpoint,"league":league,"error":f"HTTP_{status}"})
            stop_reason="API_NON_200";return None
        canonical,digest,size=canonical_payload(payload)
        snapshots.append({"endpoint":endpoint,"league":league,"identity":identity,
            "kickoff_utc":None,"retrieved_at_utc":stamp,"request_params":params,
            "http_status":status,"credits_charged":cost,"canonical_payload":canonical,
            "payload_sha256":digest,"payload_bytes":size})
        spent+=cost;remaining=remaining_credits(headers)
        if remaining is None: stop_reason="CREDIT_HEADER_MISSING_STOPPED"
        return payload

    status=call("get_data_status",None,"all_datasets",{})
    if status is None or remaining is None:
        stop_reason=stop_reason or "DATA_STATUS_UNAVAILABLE"
    else:
        initial=remaining+COSTS["get_data_status"]
        allowed=min(max_credits,max(0,initial-reserve_credits))
        if allowed<spent+COSTS["get_shot_map"]:
            stop_reason="PIT_CREDIT_RESERVE_PROTECTED"
        else:
            for league,slug in LEAGUES.items():
                if spent+COSTS["get_shot_map"]>allowed:
                    stop_reason="PER_RUN_CREDIT_CAP";break
                if remaining is None or remaining-COSTS["get_shot_map"]<reserve_credits:
                    stop_reason="PIT_CREDIT_RESERVE_PROTECTED";break
                params={"league":slug,"season":season,"include_shots":True}
                payload=call("get_shot_map",league,f"{season}_{slug}_leaguewide",params)
                if payload is None: break
                stats=shotmap_summary(payload)
                league_stats[league]=stats
                if not stats["has_shot_rows"]:
                    stop_reason="NO_LEAGUE_WIDE_SHOT_ROWS_STOPPED"
                    break
                if remaining is None: break

    ingest={"schema":"strikerapi-private-snapshots-v1","snapshots":snapshots}
    (out/"ingest_payload.json").write_text(json.dumps(ingest,ensure_ascii=False),encoding="utf-8")
    summary={"schema":"strikerapi-season-league-shotmap-v1","season":season,
        "season_label":f"{season}-{str(season+1)[-2:]}","team_filter":None,
        "max_credits":max_credits,"reserve_credits":reserve_credits,
        "estimated_credits_used":spent,"provider_credits_remaining":remaining,
        "stop_reason":stop_reason,"snapshot_count":len(snapshots),
        "league_stats":league_stats,"errors":errors,
        "semantics":"Season-wide league-filtered shot-map request with no team filter. Shot-level xg_point_in_time is usable only for fully verified league fixtures; 2,000-shot response cap may truncate older matches. No team stats or cup aggregates are substituted.",
        "raw_payloads_private":True}
    (out/"summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(summary,ensure_ascii=False))
    return summary


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--out",required=True)
    p.add_argument("--max-credits",type=int,default=51)
    p.add_argument("--reserve-credits",type=int,default=8)
    p.add_argument("--season",type=int,default=2025)
    a=p.parse_args()
    result=collect(os.environ.get("STRIKERAPI_API_KEY",""),Path(a.out),a.max_credits,a.reserve_credits,a.season)
    if not result["league_stats"]: raise SystemExit(2)


if __name__=="__main__":
    main()
