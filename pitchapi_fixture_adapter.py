#!/usr/bin/env python3
"""Build private point-in-time PitchAPI features from the exact fixture reconciliation."""
from __future__ import annotations
import argparse, csv, hashlib, json, re, unicodedata
from collections import defaultdict, Counter
from datetime import datetime, timezone
from pathlib import Path
from pitchapi_team_strength_builder import build

LEAGUES={"premier league":"Premier League","epl":"Premier League","laliga":"La Liga","la liga":"La Liga",
         "bundesliga":"Bundesliga","serie a":"Serie A","ligue 1":"Ligue 1"}
ALIASES={
 "man utd":"manchester united","manchester utd":"manchester united",
 "nott m forest":"nottingham forest","nottm forest":"nottingham forest",
 "spurs":"tottenham hotspur","tottenham":"tottenham hotspur",
 "man city":"manchester city","hull":"hull city","leeds":"leeds united",
 "newcastle":"newcastle united","bournemouth":"afc bournemouth",
 "brighton":"brighton hove albion","wolves":"wolverhampton wanderers",
 "west ham":"west ham united","coventry":"coventry city","ipswich":"ipswich town",
 "bayern":"bayern munchen","bayern munich":"bayern munchen",
 "fc bayern munchen":"bayern munchen","gladbach":"borussia monchengladbach",
 "dortmund":"borussia dortmund","leverkusen":"bayer leverkusen",
 "frankfurt":"eintracht frankfurt",
 "atletico":"atletico madrid","atletico de madrid":"atletico madrid",
 "alaves":"deportivo alaves","celta":"celta vigo","athletic":"athletic club",
 "ca osasuna":"osasuna","elche cf":"elche","fc barcelona":"barcelona",
 "getafe cf":"getafe","levante ud":"levante","malaga cf":"malaga",
 "r racing club":"racing santander","rc deportivo":"deportivo a coruna",
 "rcd espanyol de barcelona":"espanyol","sevilla fc":"sevilla",
 "valencia cf":"valencia","villarreal cf":"villarreal",
 "1 fc union berlin":"union berlin","1 fsv mainz 05":"mainz 05",
 "bayer 04 leverkusen":"bayer leverkusen","fc augsburg":"augsburg",
 "fc schalke 04":"schalke 04","sc freiburg":"freiburg",
 "sc paderborn 07":"paderborn","sv 07 elversberg":"elversberg",
 "sv werder bremen":"werder bremen","tsg hoffenheim":"hoffenheim",
 "internazionale":"inter","psg":"paris saint germain",
 "as monaco":"monaco","fc lorient":"lorient","losc lille":"lille",
 "olympique lyonnais":"lyon","olympique de marseille":"marseille",
 "stade rennais fc":"rennes",
 "stade brestois 29":"brest", "estac troyes":"troyes",
 "aj auxerre":"auxerre", "toulouse fc":"toulouse",
 "angers sco":"angers", "le mans fc":"le mans",
 "rc strasbourg alsace":"strasbourg", "rc lens":"lens",
 "havre athletic club":"le havre", "ogc nice":"nice"
}
def parse_utc(v):
    if not v: return None
    try:
        d=datetime.fromisoformat(str(v).replace("Z","+00:00"))
        return d.astimezone(timezone.utc) if d.tzinfo else None
    except Exception: return None
def team_key(v):
    s=unicodedata.normalize("NFKD",str(v or "")).encode("ascii","ignore").decode().casefold()
    s=re.sub(r"[^a-z0-9]+"," ",s).strip()
    return ALIASES.get(s,s)
def adapt(matches_path:Path,reconciliation_path:Path,out_dir:Path,now=None):
    now=now or datetime.now(timezone.utc)
    payload=json.loads(matches_path.read_text(encoding="utf-8"))
    if payload.get("schema")!="pitchapi-match-team-xg-v1": raise ValueError("Unexpected normalized schema")
    rec=json.loads(reconciliation_path.read_text(encoding="utf-8"))
    stamp=parse_utc(rec.get("created_at_utc"))
    if not stamp or (now-stamp).total_seconds()<0 or (now-stamp).total_seconds()>43200:
        raise ValueError("STALE_FIXTURE_RECONCILIATION")
    teammap=defaultdict(dict); normalized=[]
    for m in payload.get("matches",[]):
        league=LEAGUES.get(str(m.get("league") or "").casefold())
        if not league: continue
        row=dict(m); row["league"]=league; normalized.append(row)
        for side in ("home","away"):
            tid=row.get(f"{side}_team_id"); name=row.get(f"{side}_team")
            if not tid or not name: continue
            key=(league,team_key(name)); stamp_match=parse_utc(row.get("time_utc")) or datetime.min.replace(tzinfo=timezone.utc)
            old=teammap[key].get(str(tid))
            if old is None or stamp_match>old[1]: teammap[key][str(tid)]=(str(name).strip(),stamp_match)
    out_dir.mkdir(parents=True,exist_ok=True)
    canonical=out_dir/"normalized_match_xg_canonical.json"
    canonical.write_text(json.dumps({**payload,"matches":normalized},ensure_ascii=False,indent=2),encoding="utf-8")
    fixture_rows=[]; rejected=[]; seen=set(); upcoming=[]
    for fx in rec.get("records",[]):
        league=LEAGUES.get(str(fx.get("league") or "").casefold())
        kickoff=parse_utc(fx.get("espn_kickoff_utc"))
        if fx.get("status")!="MATCHED" or league is None or not fx.get("espn_event_id") or not kickoff or kickoff<=now: continue
        delta=fx.get("kickoff_delta_minutes")
        time_status=fx.get("kickoff_time_status")
        placeholder_time=time_status=="UNVERIFIED_PLACEHOLDER" and fx.get("open_time") in {"00:00","01:00"}
        verified_time=delta is not None and abs(float(delta))<=5
        if not (placeholder_time or verified_time):
            rejected.append({"event_id":str(fx.get("espn_event_id")),"reason":"KICKOFF_DELTA_OUT_OF_TOLERANCE"}); continue
        eid=str(fx["espn_event_id"])
        if eid in seen: rejected.append({"event_id":eid,"reason":"DUPLICATE_EVENT_ID"}); continue
        seen.add(eid); upcoming.append((fx,league,kickoff))
    rec_hash=hashlib.sha256(reconciliation_path.read_bytes()).hexdigest()
    for fx,league,kickoff in upcoming:
        hm=teammap.get((league,team_key(fx.get("open_home"))),{})
        am=teammap.get((league,team_key(fx.get("open_away"))),{})
        if len(hm)!=1 or len(am)!=1:
            rejected.append({"event_id":str(fx.get("espn_event_id")),"reason":"EXACT_PROVIDER_TEAM_ID_UNRESOLVED",
                             "home":fx.get("open_home"),"away":fx.get("open_away"),
                             "home_candidates":sorted(hm),"away_candidates":sorted(am)}); continue
        hid,(hname,_)=next(iter(hm.items())); aid,(aname,_)=next(iter(am.items()))
        if hid==aid: rejected.append({"event_id":str(fx.get("espn_event_id")),"reason":"HOME_AWAY_ID_COLLISION"}); continue
        fixture_rows.append({"fixture_id":f"{league}:{fx['espn_event_id']}","league":league,
          "date":kickoff.date().isoformat(),"home":hname,"away":aname,
          "open_home":fx.get("open_home"),"open_away":fx.get("open_away"),
          "home_team_id":hid,"away_team_id":aid,"kickoff_utc":kickoff.isoformat().replace("+00:00","Z"),
          "input_cutoff_utc":now.isoformat().replace("+00:00","Z"),
          "kickoff_time_validation":"ESPN_TIME_SOURCE_OPEN_MATCHDAY_PLACEHOLDER" if placeholder_time else "TWO_SOURCE_TIME_WITHIN_5_MIN",
          "espn_event_id":str(fx["espn_event_id"]),"fixture_reconciliation_sha256":rec_hash})
    fixture_path=out_dir/"upcoming_reconciled_fixtures.csv"
    fields=["fixture_id","league","date","home","away","open_home","open_away","home_team_id","away_team_id",
            "kickoff_utc","input_cutoff_utc","kickoff_time_validation","espn_event_id","fixture_reconciliation_sha256"]
    with fixture_path.open("w",encoding="utf-8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=fields); w.writeheader(); w.writerows(fixture_rows)
    model_path=out_dir/"pitchapi_team_strength_inputs.json"
    model=build(canonical,fixture_path)
    model_path.write_text(json.dumps(model,ensure_ascii=False,indent=2),encoding="utf-8")
    reasons=Counter(x.get("reason","UNKNOWN") for x in rejected)
    reasons.update(x.get("reason","UNKNOWN") for x in model.get("rejections",[]))
    unresolved=[x for x in rejected if x.get("reason")=="EXACT_PROVIDER_TEAM_ID_UNRESOLVED"]
    unresolved_by_league=Counter()
    for x in unresolved:
        fx=next((r for r in rec.get("records",[]) if str(r.get("espn_event_id"))==x.get("event_id")), {})
        league=LEAGUES.get(str(fx.get("league") or "").casefold(),"UNKNOWN")
        unresolved_by_league[league]+=1
    kickoff_rejections=[x for x in rejected if x.get("reason")=="KICKOFF_DELTA_OUT_OF_TOLERANCE"]
    delta_by_league=Counter()
    delta_samples=[]
    for fx in rec.get("records",[]):
        league=LEAGUES.get(str(fx.get("league") or "").casefold(),"UNKNOWN")
        delta=fx.get("kickoff_delta_minutes")
        if fx.get("status")=="MATCHED" and delta is not None and abs(float(delta))>5:
            delta_by_league[league]+=1
            if len(delta_samples)<50:
                delta_samples.append({"event_id":str(fx.get("espn_event_id") or ""),
                    "league":league,"open_date":fx.get("open_date"),"open_time":fx.get("open_time"),
                    "home":fx.get("open_home"),"away":fx.get("open_away"),
                    "kickoff_delta_minutes":delta,"espn_kickoff_utc":fx.get("espn_kickoff_utc"),
                    "open_matchday_retrieved_at_utc":rec.get("open_matchday_retrieved_at_utc"),
                    "espn_retrieved_at_utc":rec.get("espn_retrieved_at_utc")})
    return {"status":"FEATURES_READY" if model.get("team_strength") else "NO_ELIGIBLE_FEATURES",
      "reconciliation_records":len(rec.get("records",[])),"upcoming_matched_fixtures":len(upcoming),
      "cross_source_reconciled_fixtures":len(fixture_rows),
      "team_id_unresolved":len(unresolved),
      "team_id_unresolved_by_league":dict(unresolved_by_league),
      "team_id_unresolved_samples":unresolved[:50],
      "kickoff_delta_rejections":len(kickoff_rejections),
      "kickoff_delta_rejections_by_league":dict(delta_by_league),
      "kickoff_delta_rejection_samples":delta_samples,
      "fixture_rejections":len(rejected),"team_strength_rows":len(model.get("team_strength",[])),
      "feature_rejections":len(model.get("rejections",[])),"rejection_reasons":dict(reasons),
      "feature_window_last_n":model.get("window_last_n"),"minimum_games":model.get("minimum_games"),
      "source":"pitchapi_only","point_in_time_rule":"completed kickoff < target kickoff AND observed_at_utc <= input_cutoff_utc",
      "fixture_source":"two-source exact reconciliation","private_output_only":True,"output_file":str(model_path)}
def main():
    p=argparse.ArgumentParser(); p.add_argument("--matches",required=True); p.add_argument("--reconciliation",required=True); p.add_argument("--out-dir",required=True)
    a=p.parse_args(); out=Path(a.out_dir); result=adapt(Path(a.matches),Path(a.reconciliation),out)
    (out/"feature_build_summary.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
    print(json.dumps(result,ensure_ascii=False))
if __name__=="__main__": main()
