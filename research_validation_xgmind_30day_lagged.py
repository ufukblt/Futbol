#!/usr/bin/env python3
"""Validate rolling XGMind xG with a conservative 30-day availability delay.

Form history remains sourced from the separate workbook/OpenFootball track.
XG history is XGMind-only. An XGMind observation is eligible for a target only
when match_date + 30 days is strictly earlier than the target date. Current
match xG is never used to predict that match. This is a retrospective QA proxy,
not record-level PIT proof or prospective lock evidence.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from offline_model_engine import (
    load_matches, predict, summarize, outcome, brier, normalize_name,
)
from prepare_xgmind_prior_qa_workbook import read_aliases
from research_validation import (
    chronological_windows, metric_block, bootstrap_delta, reliability,
    outcome_reliability, outcome_reliability_by_league, summarize_details,
    validate_unique_matches,
)

LEAGUES = {
    "Premier League": "England", "La Liga": "Spain", "Bundesliga": "Germany",
    "Serie A": "Italy", "Ligue 1": "France",
}
EXPECTED_2025 = {"Premier League":379,"La Liga":379,"Bundesliga":306,"Serie A":380,"Ligue 1":306}
EVALUATION_FROM = date(2026,7,1)


def key(row):
    return (row["date"].isoformat(),row["league"],row["home_key"],row["away_key"])


def load_crosscheck_rows(openfootball_csv:Path, form_rows:list, aliases:dict, evaluation_from:date):
    crosscheck={}
    conflicts=0
    with openfootball_csv.open("r",encoding="utf-8-sig",newline="") as handle:
        for row in csv.DictReader(handle):
            league=row.get("league")
            if league not in LEAGUES: continue
            day=date.fromisoformat(row["date"][:10])
            home=str(row.get("home") or "").strip();away=str(row.get("away") or "").strip()
            if not home or not away: continue
            hk=normalize_name(aliases.get((league,home),home))
            ak=normalize_name(aliases.get((league,away),away))
            try: hg=int(row["home_goals"]);ag=int(row["away_goals"])
            except (TypeError,ValueError): continue
            k=(day.isoformat(),league,hk,ak)
            value={"hg":hg,"ag":ag,"source":"OpenFootball"}
            if k in crosscheck and (crosscheck[k]["hg"],crosscheck[k]["ag"])!=(hg,ag):
                conflicts+=1
                crosscheck.pop(k,None)
            elif k not in crosscheck:
                crosscheck[k]=value
    # Current-season targets are checked against the canonical workbook rows;
    # prior-season rows are checked against the full OpenFootball archive.
    current=0
    for row in form_rows:
        if row["date"]<evaluation_from: continue
        k=(row["date"].isoformat(),row["league"],row["home_key"],row["away_key"])
        value={"hg":int(row["hg"]),"ag":int(row["ag"]),"source":"Canonical workbook"}
        if k in crosscheck and (crosscheck[k]["hg"],crosscheck[k]["ag"])!=(value["hg"],value["ag"]):
            conflicts+=1
            crosscheck.pop(k,None)
        else:
            crosscheck[k]=value
            current+=1
    return crosscheck,{"openfootball_rows":sum(1 for k,v in crosscheck.items() if v["source"]=="OpenFootball"),
                       "current_workbook_rows":current,"crosscheck_score_conflicts":conflicts}


def load_xgmind_history(csv_path:Path, aliases:dict, crosscheck:dict, evaluation_from:date):
    source_hash=hashlib.sha256(csv_path.read_bytes()).hexdigest()
    seen_ids=set();seen_keys=set();accepted=[];quarantined=Counter();counts=Counter()
    current_crosscheck=Counter();prior_crosscheck=Counter()
    snapshot_date=datetime.now(timezone.utc).date()
    with csv_path.open("r",encoding="utf-8-sig",newline="") as handle:
        reader=csv.DictReader(handle)
        required={"match_id","match_date","league","country","home_team","away_team","home_score","away_score","xg_home","xg_away","data_provider"}
        if not required.issubset(set(reader.fieldnames or [])):
            raise ValueError(f"XGMind CSV missing fields: {sorted(required-set(reader.fieldnames or []))}")
        for row in reader:
            league=row["league"]
            if league not in LEAGUES or row["country"]!=LEAGUES[league]:
                continue
            day=date.fromisoformat(row["match_date"][:10])
            if day<date(2025,7,1) or day>=snapshot_date: continue
            counts[(league,"source_rows")]+=1
            if row["data_provider"].rstrip("/")!="https://xgmind.com":
                quarantined["UNEXPECTED_PROVIDER"]+=1;continue
            mid=row["match_id"].strip()
            if not mid or mid in seen_ids:
                quarantined["DUPLICATE_OR_EMPTY_ID"]+=1;continue
            seen_ids.add(mid)
            home=row["home_team"].strip();away=row["away_team"].strip()
            hk=normalize_name(aliases.get((league,home),home))
            ak=normalize_name(aliases.get((league,away),away))
            k=(day.isoformat(),league,hk,ak)
            if k in seen_keys:
                quarantined["DUPLICATE_CANONICAL_KEY"]+=1;continue
            seen_keys.add(k)
            if not row["home_score"] or not row["away_score"] or not row["xg_home"] or not row["xg_away"]:
                quarantined["MISSING_SCORE_OR_XG"]+=1;continue
            try:
                hg=int(row["home_score"]);ag=int(row["away_score"])
                hxg=float(row["xg_home"]);axg=float(row["xg_away"])
            except (TypeError,ValueError):
                quarantined["INVALID_NUMERIC"]+=1;continue
            if min(hxg,axg)<0:
                quarantined["NEGATIVE_XG"]+=1;continue
            match=crosscheck.get(k)
            if match is None:
                quarantined["NO_INDEPENDENT_SCORE_CROSSCHECK"]+=1;continue
            if match["hg"]!=hg or match["ag"]!=ag:
                quarantined["SCORE_MISMATCH"]+=1;continue
            period="prior" if day<evaluation_from else "current"
            available=day+timedelta(days=30)
            if available>snapshot_date:
                quarantined["NOT_YET_IN_30D_PUBLIC_ARCHIVE"]+=1;continue
            if period=="prior": prior_crosscheck[league]+=1
            else: current_crosscheck[league]+=1
            accepted.append({"date":day,"league":league,"home":home,"away":away,
                "home_key":hk,"away_key":ak,"hg":hg,"ag":ag,"hxg":hxg,"axg":axg,
                "xg_available_date":available,"source_match_id":mid,"source_provider":"XGMind"})
            counts[(league,period+"_accepted")]+=1
    accepted.sort(key=lambda r:(r["date"],r["league"],r["home_key"],r["away_key"]))
    return accepted,{
        "source_csv_sha256":source_hash,"source_snapshot_retrieved_at_utc":datetime.now(timezone.utc).isoformat(),
        "source_rows_by_league":{lg:counts[(lg,"source_rows")] for lg in LEAGUES},
        "accepted_rows_by_league":{lg:counts[(lg,"prior_accepted")]+counts[(lg,"current_accepted")] for lg in LEAGUES},
        "accepted_prior_rows_by_league":dict(prior_crosscheck),
        "accepted_current_rows_by_league":dict(current_crosscheck),
        "crosscheck_sources":{k:v for k,v in crosscheck_meta.items()},
        "quarantined":dict(quarantined),"accepted_rows":len(accepted),
        "availability_rule":"XGMind's documented 30-day lag; match_date + 30 days must be strictly earlier than target kickoff date. No record-level captured_at is supplied, so this is a conservative provider-lag QA proxy, not PIT proof.",
        "data_provider":"https://xgmind.com","source_license":"CC BY 4.0 dataset-level claim; upstream rights chain unverified",
    }



def evaluate_lagged(form_rows:list,xg_rows:list,evaluation_from:date,evaluation_to:date|None=None):
    targets=[r for r in form_rows if r["date"]>=evaluation_from and (evaluation_to is None or r["date"]<=evaluation_to)]
    if not targets: raise ValueError("No evaluation targets in selected period")
    details={"form":[],"xg":[],"harman50":[]}
    for target in sorted(targets,key=lambda r:(r["date"],r["league"],r["home"],r["away"])):
        form_history=[r for r in form_rows if r["date"]<target["date"]]
        # Source xG rows must be from an earlier match AND demonstrably past the
        # provider's conservative 30-day public-release delay.
        xg_history=[r for r in xg_rows if r["league"]==target["league"] and
                    r["date"]<target["date"] and r["xg_available_date"]<target["date"]]
        home=target.get("home_key",normalize_name(target["home"]))
        away=target.get("away_key",normalize_name(target["away"]))
        pf=predict(form_history,target["league"],home,away,"form")
        px=predict(xg_history,target["league"],home,away,"xg")
        predictions={"form":pf,"xg":px}
        if pf is not None and px is not None:
            predictions["harman50"]=summarize(
                (pf["lambda_home"]+px["lambda_home"])/2,
                (pf["lambda_away"]+px["lambda_away"])/2)
        actual=outcome(target["hg"],target["ag"])
        actual_score=f'{int(target["hg"])}-{int(target["ag"])}'
        for model,pred in predictions.items():
            if pred is None: continue
            probs=[pred["p_home"],pred["p_draw"],pred["p_away"]]
            sh,sa=map(int,pred["score"].split("-"))
            details[model].append({
                "date":target["date"].isoformat(),"league":target["league"],
                "home":target["home"],"away":target["away"],"actual_score":actual_score,
                "log_loss":-math.log(max(probs[actual],1e-12)),"brier":brier(probs,actual),
                "correct_1x2":max(range(3),key=probs.__getitem__)==actual,
                "p_home":probs[0],"p_draw":probs[1],"p_away":probs[2],"actual_outcome":actual,
                "exact":pred["score"]==actual_score,
                "top3_hit":actual_score in {x["score"] for x in pred["top3"]},
                "top1_score_probability":pred["score_probability"],
                "within1":abs(sh-target["hg"])<=1 and abs(sa-target["ag"])<=1,
            })
    return details


def build_report(workbook:Path,history_csv:Path,openfootball_csv:Path,alias_workbook:Path|None,minimum:int,evaluation_from:date,evaluation_to:date|None):
    form_rows=load_matches(workbook)
    if evaluation_to is not None:
        form_rows=[r for r in form_rows if r["date"]<=evaluation_to]
    aliases=read_aliases(alias_workbook or workbook)
    crosscheck,crosscheck_meta=load_crosscheck_rows(openfootball_csv,form_rows,aliases,evaluation_from)
    xg_rows,source_audit=load_xgmind_history(history_csv,aliases,crosscheck,evaluation_from)
    source_audit["crosscheck_meta"]=crosscheck_meta
    details=evaluate_lagged(form_rows,xg_rows,evaluation_from,evaluation_to)
    validate_unique_matches([{"date":r["date"],"league":r["league"],"home":r["home"],"away":r["away"]} for r in details["form"]])
    chunks,feasible,partition=chronological_windows(details,list(LEAGUES),minimum)
    windows=[]
    for i,league_keys in enumerate(chunks,1):
        sets={lg:set(keys) for lg,keys in league_keys.items()}
        by_model={m:[r for r in arr if (r["date"],r["league"],r["home"],r["away"]) in sets.get(r["league"],set())] for m,arr in details.items()}
        by_league={lg:{m:metric_block([r for r in arr if r["league"]==lg]) for m,arr in by_model.items()} for lg in LEAGUES}
        minimums={m:all(by_league[lg][m]["matches"]>=minimum for lg in LEAGUES) for m in by_model}
        dates=[k[0] for values in league_keys.values() for k in values]
        windows.append({"window":i,"start":min(dates) if dates else None,"end":max(dates) if dates else None,
            "league_ranges":{lg:[keys[0][0],keys[-1][0]] if keys else None for lg,keys in league_keys.items()},
            "models":{m:metric_block(arr) for m,arr in by_model.items()},
            "by_league":by_league,"model_window_minimums_met":minimums,
            "all_models_minimums_met":all(minimums.values()),"league_window_minimums_met":minimums.get("form",False)})
    comparisons={}
    for model in ("xg","harman50"):
        for metric in ("log_loss","brier","exact","top3_hit"):
            comparisons[f"{model}_minus_form_{metric}"]=bootstrap_delta(details[model],details["form"],key=metric)
    release={
        "historical_window_coverage":feasible and all(w["all_models_minimums_met"] for w in windows),
        "form_window_coverage":feasible and all(w["model_window_minimums_met"].get("form",False) for w in windows),
        "xg_window_coverage":feasible and all(w["model_window_minimums_met"].get("xg",False) for w in windows),
        "harman50_window_coverage":feasible and all(w["model_window_minimums_met"].get("harman50",False) for w in windows),
        "prospective_locks":None,"prospective_lock_status":"NOT_QUERIED_BY_THIS_OFFLINE_SCRIPT",
        "minimum_prospective_locks_required":100,"decision":"HOLD",
        "reason":"Rolling XGMind xG uses a strict 30-day publication-delay proxy; this remains retrospective QA, not prospective lock evidence or record-level PIT proof.",
    }
    return {
        "schema":"xgmind-30day-lagged-three-window-validation-v1",
        "created_at_utc":datetime.now(timezone.utc).isoformat(),
        "source_workbook":workbook.name,"scope":"2026/27 targets; Form from separate workbook/OpenFootball history; XG from XGMind only.",
        "evaluation_period":{"from":evaluation_from.isoformat(),"to":evaluation_to.isoformat() if evaluation_to else None},
        "method":{"xg_source":"XGMind only","form_source":"separate workbook/OpenFootball result history",
            "xg_availability":"match_date + 30 days must be strictly earlier than target date",
            "same_day_targets_excluded":True,"same_day_clusters_indivisible":True,
            "minimum_league_window_matches":minimum,"partition":partition},
        "xgmind_source_audit":source_audit,"overall":summarize_details(details),
        "windows":windows,"paired_comparisons":comparisons,
        "top1_score_probability_reliability":{m:reliability(a) for m,a in details.items()},
        "one_vs_rest_1x2_reliability":{m:outcome_reliability(a) for m,a in details.items()},
        "one_vs_rest_1x2_reliability_by_league":outcome_reliability_by_league(details),
        "release_gate":release,
    }


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--workbook",required=True)
    p.add_argument("--history-csv",required=True)
    p.add_argument("--openfootball-csv",required=True)
    p.add_argument("--alias-workbook",default=None)
    p.add_argument("--min-league-window",type=int,default=20)
    p.add_argument("--evaluation-from",default="2026-07-01")
    p.add_argument("--evaluation-to",default="2027-06-30")
    p.add_argument("--out",default="research_outputs/xgmind_30day_lagged_three_window_validation.json")
    a=p.parse_args()
    end=date.fromisoformat(a.evaluation_to) if a.evaluation_to else None
    report=build_report(Path(a.workbook),Path(a.history_csv),Path(a.openfootball_csv),Path(a.alias_workbook) if a.alias_workbook else None,a.min_league_window,date.fromisoformat(a.evaluation_from),end)
    out=Path(a.out);out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({"overall":report["overall"],"windows":[{"window":w["window"],"range":[w["start"],w["end"]],"by_league":{lg:{m:w["by_league"][lg][m]["matches"] for m in ("form","xg","harman50")} for lg in LEAGUES},"gates":w["model_window_minimums_met"]} for w in report["windows"]],"source_audit":report["xgmind_source_audit"],"release_gate":report["release_gate"]},ensure_ascii=False))


if __name__=="__main__":
    main()
