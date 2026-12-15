#!/usr/bin/env python3
"""Form-only retrospective validation on the isolated OpenFootball results cohort."""
from __future__ import annotations
import argparse,csv,json
from datetime import date
from pathlib import Path
from offline_model_engine import evaluate,normalize_name
from research_validation import chronological_windows,metric_block,match_key

LEAGUES=["Premier League","La Liga","Bundesliga","Serie A","Ligue 1"]

def load_results(path):
    rows=[]
    with Path(path).open(encoding="utf-8-sig",newline="") as f:
        for r in csv.DictReader(f):
            if r.get("league") not in LEAGUES: continue
            rows.append({"date":date.fromisoformat(r["date"]),"league":r["league"],
                "home":r["home"],"away":r["away"],"home_key":normalize_name(r["home"]),
                "away_key":normalize_name(r["away"]),"hg":int(r["home_goals"]),
                "ag":int(r["away_goals"]),"hxg":None,"axg":None})
    rows.sort(key=lambda x:(x["date"],x["league"],x["home"],x["away"]))
    keys=[(r["date"],r["league"],r["home"],r["away"]) for r in rows]
    if len(keys)!=len(set(keys)): raise ValueError("duplicate historical match keys")
    found={r["league"] for r in rows}
    missing=sorted(set(LEAGUES)-found)
    if missing: raise ValueError(f"missing target leagues: {missing}")
    return rows

def validate(path,minimum=20):
    rows=load_results(path)
    summary,details=evaluate(rows)
    form=details["form"]
    chunks,feasible,info=chronological_windows(details,LEAGUES,minimum)
    windows=[]
    for i,part in enumerate(chunks,1):
        by_league={}
        for league in LEAGUES:
            keys=set(part[league])
            subset=[r for r in form if match_key(r) in keys]
            by_league[league]=metric_block(subset)
        windows.append({"window":i,"by_league":by_league,
            "minimums_met":all(by_league[l]["matches"]>=minimum for l in LEAGUES)})
    passed=feasible and all(w["minimums_met"] for w in windows)
    return {"schema":"openfootball-form-only-validation-v1","source_file":Path(path).name,
        "matches_loaded":len(rows),"scope":"2025/26 OpenFootball scores only; Form model only; no xG/Harman; no canonical workbook writes",
        "overall_form":summary["form"],"partition":info,"windows":windows,
        "historical_three_window_gate":passed,"decision":"HISTORICAL_FORM_COHORT_PASS" if passed else "HOLD"}

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--csv",required=True)
    ap.add_argument("--out",default="research_outputs/openfootball_form_validation.json")
    ap.add_argument("--min-per-league-window",type=int,default=20)
    args=ap.parse_args()
    result=validate(args.csv,args.min_per_league_window)
    out=Path(args.out);out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(result,ensure_ascii=False))
    if not result["historical_three_window_gate"]: raise SystemExit(2)
if __name__=="__main__": main()
