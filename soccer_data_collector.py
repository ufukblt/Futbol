#!/usr/bin/env python3
"""Free-tier Soccer Data collector. API key is read only from SOCCER_DATA_KEY.
Never infers missing stats; raw responses and checksums are retained per retrieval.
"""
from __future__ import annotations
import argparse, hashlib, json, os, time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

ROOT=Path(__file__).resolve().parent
OUT=ROOT/"soccer_data_snapshots"
BASE="https://api.soccer-data.co/v1"
LEAGUES={
 "Premier League":"competition_705uv6jm8myn",
 "La Liga":"competition_ozwhqjc3z9ic",
 "Bundesliga":"competition_897d0j7x1ypu",
 "Serie A":"competition_oerg2ei7clgj",
 "Ligue 1":"competition_7x8p84ket95z",
}
FREE_DAILY_BUDGET=45  # leave 5 requests as a safety margin under the documented 50/day free allowance

class ApiClient:
    def __init__(self,key,budget=FREE_DAILY_BUDGET):
        if not key: raise ValueError("SOCCER_DATA_KEY is not set")
        self.key=key; self.budget=budget; self.calls=0; self.headers_seen=[]
    def get(self,path,params=None):
        if self.calls>=self.budget: raise RuntimeError("LOCAL_DAILY_BUDGET_REACHED")
        url=BASE+path
        if params: url+="?"+urlencode(params)
        req=Request(url,headers={"X-Api-Key":self.key,"Accept":"application/json","User-Agent":"FutbolModel-FreeDataCollector/1.0"})
        self.calls+=1
        try:
            with urlopen(req,timeout=30) as res:
                raw=res.read()
                meta={k:v for k,v in res.headers.items() if k.lower().startswith(("x-ratelimit","x-daily","x-cache","retry-after"))}
        except HTTPError as exc:
            body=exc.read().decode("utf-8","replace")[:1000]
            if exc.code==429: raise RuntimeError("API_QUOTA_OR_RATE_LIMIT: "+body)
            raise RuntimeError(f"API_HTTP_{exc.code}: {body}")
        data=json.loads(raw.decode("utf-8"))
        self.headers_seen.append(meta)
        return data,raw,meta

def digest(raw): return hashlib.sha256(raw).hexdigest()
def save_raw(folder,name,raw):
    path=folder/name; path.write_bytes(raw)
    return {"file":name,"bytes":len(raw),"sha256":digest(raw)}

def pair_value(block):
    if not isinstance(block,dict): return None,None
    return block.get("home"),block.get("away")

def normalize_stats(payload,match,stamp):
    data=payload.get("data") or {}
    overview=data.get("overview") or {}
    shots=data.get("shots") or {}
    attack=data.get("attack") or {}
    def get(group,key,period="all"):
        item=(group or {}).get(key)
        if not isinstance(item,dict): return None,None
        return pair_value(item.get(period))
    hx,ax=get(overview,"expected_goals")
    nhx,nax=get(data,"np_expected_goals")
    bc_h,bc_a=get(overview,"big_chances")
    sot_h,sot_a=get(shots,"shots_on_target")
    total_h,total_a=get(shots,"total_shots")
    corners_h,corners_a=get(overview,"corner_kicks")
    yc_h,yc_a=get(overview,"yellow_cards")
    rc_h,rc_a=get(overview,"red_cards")
    return {
      "provider":"soccer-data.co","retrieved_at_utc":stamp,"match_id":data.get("match_id") or match.get("id"),
      "competition_id":match.get("competition_id"),"season_id":match.get("season_id"),
      "league":match.get("competition_name"),"kickoff_utc":match.get("utc_date"),
      "home":(match.get("home_team") or {}).get("name"),"away":(match.get("away_team") or {}).get("name"),
      "status":match.get("status"),"home_xg":hx,"away_xg":ax,"home_npxg":nhx,"away_npxg":nax,
      "home_big_chances":bc_h,"away_big_chances":bc_a,"home_shots":total_h,"away_shots":total_a,
      "home_shots_on_target":sot_h,"away_shots_on_target":sot_a,
      "home_corners":corners_h,"away_corners":corners_a,
      "home_yellow_cards":yc_h,"away_yellow_cards":yc_a,"home_red_cards":rc_h,"away_red_cards":rc_a,
      "xg_available":match.get("xg_available"),"raw_response_sha256":None
    }

def run_stats(client,folder,stamp,max_detail):
    records=[]; calls_before=client.calls; completed=[]
    for league,cid in LEAGUES.items():
        comp,raw,_=client.get(f"/competitions/{cid}")
        save_raw(folder,f"competition_{cid}.json",raw)
        comp_data=comp.get("data") or {}
        season=comp_data.get("current_season_id")
        if not season:
            records.append({"league":league,"status":"BLOCKED_NO_CURRENT_SEASON_ID"}); continue
        page=1
        while True:
            body,raw,_=client.get("/matches",{"competition_id":cid,"season_id":season,"status":"finished","per_page":100,"page":page})
            save_raw(folder,f"matches_{cid}_page{page}.json",raw)
            rows=body.get("data") or []
            for m in rows:
                m["competition_name"]=league
            completed.extend(rows)
            meta=body.get("meta") or {}
            total_pages=int(meta.get("total_pages") or 1)
            if page>=total_pages: break
            page+=1
    index_path=folder/"match_index.json"
    (folder/"match_index.json").write_text(json.dumps(completed,ensure_ascii=False,indent=2),encoding="utf-8")
    # Stable order and xG-available priority; each match detail is one API call.
    candidates=[m for m in completed if m.get("id") and m.get("xg_available") is True]
    candidates.sort(key=lambda m:(m.get("utc_date") or "",m.get("id") or ""))
    existing=set()
    for p in OUT.glob("*/stats_*.json"):
        try: existing.add(p.stem.replace("stats_",""))
        except Exception: pass
    selected=[m for m in candidates if m["id"] not in existing][:max_detail]
    normalized=[]
    for m in selected:
        try:
            body,raw,_=client.get(f"/matches/{m['id']}/stats")
            file=save_raw(folder,f"stats_{m['id']}.json",raw)
            row=normalize_stats(body,m,stamp); row["raw_response_sha256"]=file["sha256"]
            normalized.append(row)
            records.append({"match_id":m["id"],"league":m.get("competition_name"),"status":"FETCHED_STATS",**file})
        except RuntimeError as exc:
            records.append({"match_id":m["id"],"status":"UNAVAILABLE","error":str(exc)})
            if "BUDGET_REACHED" in str(exc) or "QUOTA_OR_RATE_LIMIT" in str(exc): break
    (folder/"normalized_stats.json").write_text(json.dumps(normalized,ensure_ascii=False,indent=2),encoding="utf-8")
    return {"matches_indexed":len(completed),"xg_candidate_matches":len(candidates),
            "stats_fetched":len(normalized),"calls_used":client.calls-calls_before,"records":records}

def run_prematch(client,folder,stamp,max_matches):
    records=[]; calls_before=client.calls; upcoming=[]
    for league,cid in LEAGUES.items():
        comp,raw,_=client.get(f"/competitions/{cid}")
        save_raw(folder,f"competition_{cid}.json",raw)
        season=(comp.get("data") or {}).get("current_season_id")
        if not season: continue
        body,raw,_=client.get("/matches",{"competition_id":cid,"season_id":season,"status":"scheduled","per_page":100,"sort":"utc_date"})
        save_raw(folder,f"scheduled_{cid}.json",raw)
        for m in body.get("data") or []:
            m["competition_name"]=league
            try: kick=datetime.fromisoformat(m["utc_date"].replace("Z","+00:00"))
            except Exception: continue
            if datetime.now(timezone.utc)<=kick<=datetime.now(timezone.utc)+timedelta(hours=72):
                upcoming.append(m)
    upcoming.sort(key=lambda m:m.get("utc_date") or "")
    seen_teams=set()
    for m in upcoming[:max_matches]:
        mid=m.get("id")
        if not mid: continue
        try:
            body,raw,_=client.get(f"/matches/{mid}/lineups")
            file=save_raw(folder,f"lineups_{mid}.json",raw)
            d=body.get("data") or {}
            lineups=d.get("lineups") or d
            records.append({"match_id":mid,"league":m["competition_name"],"kind":"lineups",
                "confirmed":d.get("confirmed"),"type":d.get("type"),"file":file["file"],"sha256":file["sha256"]})
        except RuntimeError as exc:
            records.append({"match_id":mid,"kind":"lineups","status":"UNAVAILABLE","error":str(exc)})
            if "BUDGET_REACHED" in str(exc) or "QUOTA_OR_RATE_LIMIT" in str(exc): break
        for side in ("home_team","away_team"):
            team=m.get(side) or {}; tid=team.get("id")
            if not tid or tid in seen_teams or client.calls>=client.budget: continue
            seen_teams.add(tid)
            try:
                body,raw,_=client.get(f"/teams/{tid}/injuries-suspensions")
                file=save_raw(folder,f"absences_{tid}.json",raw)
                records.append({"match_id":mid,"team_id":tid,"team":team.get("name"),"kind":"absences",
                    "file":file["file"],"sha256":file["sha256"]})
            except RuntimeError as exc:
                records.append({"match_id":mid,"team_id":tid,"kind":"absences","status":"UNAVAILABLE","error":str(exc)})
                if "BUDGET_REACHED" in str(exc) or "QUOTA_OR_RATE_LIMIT" in str(exc): break
        if client.calls<client.budget:
            try:
                body,raw,_=client.get(f"/matches/{mid}/referee")
                file=save_raw(folder,f"referee_{mid}.json",raw)
                records.append({"match_id":mid,"league":m["competition_name"],"kind":"referee",
                    "file":file["file"],"sha256":file["sha256"]})
            except RuntimeError as exc:
                records.append({"match_id":mid,"kind":"referee","status":"UNAVAILABLE","error":str(exc)})
        if client.calls>=client.budget: break
    return {"upcoming_within_72h":len(upcoming),"matches_selected":min(len(upcoming),max_matches),
            "calls_used":client.calls-calls_before,"records":records}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--mode",choices=("stats","prematch"),default="stats")
    p.add_argument("--budget",type=int,default=FREE_DAILY_BUDGET)
    p.add_argument("--max-detail",type=int,default=30)
    p.add_argument("--max-matches",type=int,default=8)
    a=p.parse_args()
    now=datetime.now(timezone.utc); stamp=now.strftime("%Y%m%dT%H%M%SZ")
    folder=OUT/stamp; folder.mkdir(parents=True,exist_ok=False)
    client=ApiClient(os.environ.get("SOCCER_DATA_KEY"),a.budget)
    try:
        result=run_stats(client,folder,now.isoformat(),a.max_detail) if a.mode=="stats" else run_prematch(client,folder,now.isoformat(),a.max_matches)
        status="OK"
    except Exception as exc:
        result={"error":f"{type(exc).__name__}: {exc}"}; status="FAIL"
    manifest={"schema":"soccer-data-free-tier-snapshot-v1","status":status,"source":"Soccer Data API",
      "created_at_utc":now.isoformat(),"mode":a.mode,"daily_budget":a.budget,
      "calls_used":client.calls,"calls_remaining_local":max(0,a.budget-client.calls),
      "rate_limit_headers":client.headers_seen,"result":result,
      "policy":"Raw JSON preserved with SHA-256. Null values remain null. API key is never written to disk. Odds are not requested because they require a paid plan."}
    (folder/"manifest.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding="utf-8")
    OUT.mkdir(exist_ok=True)
    (OUT/"latest.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({"status":status,"mode":a.mode,"calls_used":client.calls,
      "calls_remaining_local":max(0,a.budget-client.calls),"result_summary":{k:v for k,v in result.items() if k not in ("records",)}} ,ensure_ascii=False))
    return 0 if status=="OK" else 2
if __name__=="__main__": raise SystemExit(main())
