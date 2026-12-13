#!/usr/bin/env python3
"""Collect point-in-time shot xG for exact league-stage matches and build venue-specific team inputs.

Input CSV must contain completed, exact-ID matches from list_games(stage=league):
game_id,league,stage,kickoff_utc,home_team,away_team,home_team_id,away_team_id
Only shot.xg_point_in_time is used. Raw provider payloads are never written.
"""
from __future__ import annotations
import argparse, csv, hashlib, json, os, time
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from strikerapi_collector import post, provider_league_slug, utc_now

COST_PER_MATCH = 10
LEAGUES = {"Premier League","La Liga","Bundesliga","Serie A","Ligue 1"}
REQUIRED = {"game_id","league","stage","kickoff_utc","home_team","away_team","home_team_id","away_team_id"}

def parse_utc(value):
    dt=datetime.fromisoformat(str(value).replace("Z","+00:00"))
    if dt.tzinfo is None: raise ValueError("kickoff_utc must include timezone")
    return dt.astimezone(timezone.utc)

def read_games(path):
    with open(path,encoding="utf-8-sig",newline="") as f:
        reader=csv.DictReader(f); rows=list(reader)
        missing=REQUIRED-set(reader.fieldnames or [])
    if missing: raise ValueError(f"missing CSV columns: {sorted(missing)}")
    seen=set()
    for r in rows:
        gid=str(r["game_id"]).strip()
        if not gid or gid in seen: raise ValueError("blank or duplicate game_id")
        seen.add(gid)
        if r["league"] not in LEAGUES: raise ValueError(f"unsupported league: {r['league']}")
        if str(r["stage"]).casefold()!="league": raise ValueError("only stage=league matches are accepted")
        if not r["home_team_id"].strip() or not r["away_team_id"].strip(): raise ValueError("both exact team IDs are required")
        parse_utc(r["kickoff_utc"])
    return rows

def summarize_events(payload, home_id, away_id):
    data=payload.get("data",payload) if isinstance(payload,dict) else None
    events=data.get("events") if isinstance(data,dict) else None
    if not isinstance(events,list): raise ValueError("expected data.events list")
    if data.get("next_offset") is not None:
        raise ValueError("shot event response is paginated; incomplete event coverage is not accepted")
    shot_event_count=sum(1 for event in events if isinstance(event,dict) and isinstance(event.get("shot"),dict))
    if shot_event_count == 0:
        return {str(home_id):None,str(away_id):None}, {str(home_id):0,str(away_id):0}, {str(home_id):0,str(away_id):0}, len(events)
    sums={str(home_id):0.0,str(away_id):0.0}
    counts={str(home_id):0,str(away_id):0}
    missing={str(home_id):0,str(away_id):0}
    for event in events:
        if not isinstance(event,dict): raise ValueError("event row is not an object")
        shot=event.get("shot")
        if not isinstance(shot,dict): continue
        tid=str(event.get("team_id") or "")
        if tid not in sums: continue
        value=shot.get("xg_point_in_time")
        if value is None:
            missing[tid]+=1
            continue
        if isinstance(value,bool) or not isinstance(value,(int,float)) or value<0:
            raise ValueError("xg_point_in_time must be a non-negative number or null")
        sums[tid]+=float(value); counts[tid]+=1
    out={}
    for tid in sums:
        if missing[tid]:
            out[tid]=None
        else:
            out[tid]=round(sums[tid],6)
    return out,counts,missing,len(events)

def _credits_remaining(headers):
    for key, value in (headers or {}).items():
        if str(key).casefold() == "x-credits-remaining":
            try:
                return int(value)
            except (TypeError, ValueError):
                return None
    return None


def collect(games,out,key,max_credits,delay=0.2):
    if not 10<=max_credits<=125: raise ValueError("max_credits must be 10..125")
    rows=read_games(games)
    root=Path(out); root.mkdir(parents=True,exist_ok=True)
    used=0; matches=[]; errors=[]; hashes=[]
    provider_credits_remaining=None
    for row in rows:
        if used+COST_PER_MATCH>max_credits:
            break
        if provider_credits_remaining is not None and provider_credits_remaining < COST_PER_MATCH:
            errors.append({"game_id":str(row["game_id"]),"league":row["league"],"error":"PROVIDER_CREDITS_LOW"})
            break
        stamp=utc_now()
        league_slug=provider_league_slug(row["league"])
        params={"game_id":str(row["game_id"]),"league":league_slug,"kind":"shots"}
        try:
            payload,status,headers=post("get_events",params,key)
            # A successful HTTP response consumes credits even if payload validation fails.
            used += COST_PER_MATCH
            provider_credits_remaining = _credits_remaining(headers)
            raw=json.dumps(payload,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()
            digest=hashlib.sha256(raw).hexdigest()
            xg,counts,missing,event_count=summarize_events(payload,row["home_team_id"],row["away_team_id"])
            matches.append({
                "game_id":str(row["game_id"]),"league":row["league"],"stage":"league",
                "kickoff_utc":parse_utc(row["kickoff_utc"]).isoformat().replace("+00:00","Z"),
                "home_team":row["home_team"],"away_team":row["away_team"],
                "home_team_id":str(row["home_team_id"]),"away_team_id":str(row["away_team_id"]),
                "home_xg_point_in_time":xg[str(row["home_team_id"])],
                "away_xg_point_in_time":xg[str(row["away_team_id"])],
                "home_shots_with_pit_xg":counts[str(row["home_team_id"])],
                "away_shots_with_pit_xg":counts[str(row["away_team_id"])],
                "home_shots_missing_pit_xg":missing[str(row["home_team_id"])],
                "away_shots_missing_pit_xg":missing[str(row["away_team_id"])],
                "event_count":event_count,"observed_at_utc":stamp,
                "source_snapshot_sha256":digest,"http_status":status
            })
            hashes.append(digest)
        except (RuntimeError,ValueError) as exc:
            errors.append({"game_id":str(row["game_id"]),"league":row["league"],"error":str(exc)})
            if "HTTP_402" in str(exc):
                break
        time.sleep(max(0,delay))
    # Aggregate each club's most recent five league-only venue matches.
    buckets=defaultdict(list)
    for m in matches:
        if m["home_xg_point_in_time"] is not None and m["away_xg_point_in_time"] is not None:
            buckets[(m["league"],m["home_team"],m["home_team_id"],"home")].append(
                (m["kickoff_utc"],m["home_xg_point_in_time"],m["away_xg_point_in_time"],m["source_snapshot_sha256"],m["observed_at_utc"]))
            buckets[(m["league"],m["away_team"],m["away_team_id"],"away")].append(
                (m["kickoff_utc"],m["away_xg_point_in_time"],m["home_xg_point_in_time"],m["source_snapshot_sha256"],m["observed_at_utc"]))
    strengths=[]
    for (league,team,team_id,venue),items in sorted(buckets.items()):
        items=sorted(items,key=lambda x:x[0])[-5:]
        if len(items)<3: continue
        dig=hashlib.sha256("|".join(x[3] for x in items).encode()).hexdigest()
        strengths.append({"league":league,"team":team,"team_id":team_id,"venue":venue,
            "xg_for":round(sum(x[1] for x in items)/len(items),6),
            "xg_against":round(sum(x[2] for x in items)/len(items),6),
            "games":len(items),"competition_scope":"league_only",
            "observed_at_utc":max(x[4] for x in items),
            "source_snapshot_sha256":dig})
    result={"schema":"strikerapi-pit-xg-collector-v1","created_at_utc":utc_now(),
        "budget_credits":max_credits,"estimated_credits_used":used,
        "provider_credits_remaining":provider_credits_remaining,
        "matches_requested":len(rows),"matches_collected":len(matches),"errors":errors,
        "budget_skipped_matches":max(0,len(rows)-len(matches)-len(errors)),
        "team_strength_rows":len(strengths),"raw_payloads_committed":False,
        "matches":matches,"team_strength":strengths,
        "limitations":["Only exact stage=league input rows are accepted.",
          "Only xg_point_in_time is used; current/revalued xG is ignored.",
          "Team aggregates require at least three complete league-stage matches at the same venue.",
          "This collector does not discover fixtures; game IDs must come from an exact list_games(stage=league) result."]}
    (root/"summary.json").write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
    (root/"model_inputs.json").write_text(json.dumps({
        "schema":"strikerapi-team-strength-input-v1","created_at_utc":result["created_at_utc"],
        "source":"strikerapi_get_events_xg_point_in_time","competition_scope":"league_only",
        "team_strength":strengths,"matches":matches,
        "note":"Venue-specific team aggregates from the last five exact league-stage matches using xg_point_in_time."
    },ensure_ascii=False,indent=2),encoding="utf-8")
    return result

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--games",required=True);p.add_argument("--out",default="strikerapi_pit_xg")
    p.add_argument("--max-credits",type=int,default=120);p.add_argument("--delay",type=float,default=0.2)
    a=p.parse_args();key=os.environ.get("STRIKERAPI_API_KEY")
    if not key:p.error("STRIKERAPI_API_KEY is required; never paste it into chat or source code")
    print(json.dumps(collect(a.games,a.out,key,a.max_credits,a.delay),ensure_ascii=False,indent=2))
if __name__=="__main__":main()
