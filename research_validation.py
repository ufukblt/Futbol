#!/usr/bin/env python3
"""Three-window chronological research validation; never promotes a model."""
from __future__ import annotations
import argparse, json, math, random
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from offline_model_engine import load_matches, evaluate

ROOT=Path(__file__).resolve().parent
DEFAULT_WORKBOOK=ROOT/"data"/"2026_27_Futbol_Model_Merkezi_v11_ZAMAN_DUYARLI_TAKIM_GUCU.xlsx"
OUT=ROOT/"research_outputs"
WINDOWS=3
BOOTSTRAPS=4000
SEED=20261209

def mean(rows,key):
    vals=[float(r[key]) for r in rows if r.get(key) is not None]
    return sum(vals)/len(vals) if vals else None

def metric_block(rows):
    n=len(rows)
    if not n: return {"matches":0}
    return {
      "matches":n,
      "log_loss":round(mean(rows,"log_loss"),6),
      "brier":round(mean(rows,"brier"),6),
      "accuracy_1x2_pct":round(100*sum(bool(x["correct_1x2"]) for x in rows)/n,2),
      "exact_score_pct":round(100*sum(bool(x["exact"]) for x in rows)/n,2),
      "top3_exact_score_pct":round(100*sum(bool(x["top3_hit"]) for x in rows)/n,2),
      "within1_score_pct":round(100*sum(bool(x["within1"]) for x in rows)/n,2),
    }

def match_key(row):
    return (row["date"],row["league"],row["home"],row["away"])

def validate_unique_matches(rows):
    seen=set()
    for row in rows:
        k=match_key(row)
        if k in seen:
            raise ValueError(f"duplicate match key: {k}")
        seen.add(k)
    return len(seen)

def bootstrap_delta(a,b,key="log_loss",iterations=BOOTSTRAPS,seed=SEED):
    if isinstance(iterations,bool) or not isinstance(iterations,int) or iterations<100:
        raise ValueError("iterations must be an integer >= 100")
    validate_unique_matches(a)
    validate_unique_matches(b)
    aa={ (x["date"],x["league"],x["home"],x["away"]):x for x in a}
    bb={ (x["date"],x["league"],x["home"],x["away"]):x for x in b}
    keys=sorted(set(aa)&set(bb))
    if len(keys)<2: return {"paired_matches":len(keys),"delta_mean":None,"ci95_low":None,"ci95_high":None}
    diffs=[aa[k][key]-bb[k][key] for k in keys]
    by_date=defaultdict(list)
    for k,diff in zip(keys,diffs): by_date[k[0]].append(diff)
    clusters=[sum(values)/len(values) for _,values in sorted(by_date.items())]
    rng=random.Random(seed+len(keys)+len(clusters))
    draws=[]
    for _ in range(iterations):
        draws.append(sum(clusters[rng.randrange(len(clusters))] for _ in clusters)/len(clusters))
    draws.sort()
    return {"paired_matches":len(keys),"date_clusters":len(clusters),
      "delta_match_mean":round(sum(diffs)/len(diffs),6),
      "delta_date_cluster_mean":round(sum(clusters)/len(clusters),6),
      "ci95_low":round(draws[int(.025*iterations)],6),
      "ci95_high":round(draws[min(iterations-1,int(.975*iterations))],6),
      "interpretation":"Date-cluster bootstrap; negative favors first model; interval crossing zero means no clear paired evidence."}

def reliability(rows):
    bins=[]
    edges=[0,.05,.10,.15,.20,.25,.30,.40,.50,1.01]
    for lo,hi in zip(edges[:-1],edges[1:]):
        part=[r for r in rows if lo<=r["top1_score_probability"]<hi]
        if part:
            bins.append({"probability_bin":f"{lo:.2f}-{min(hi,1):.2f}","matches":len(part),
              "mean_predicted_top1_probability":round(mean(part,"top1_score_probability"),4),
              "observed_top1_exact_pct":round(100*sum(bool(x["exact"]) for x in part)/len(part),2)})
    return bins

def outcome_reliability(rows):
    """One-vs-rest calibration bins for home/draw/away probabilities."""
    edges=[0,.1,.2,.3,.4,.5,.6,.7,.8,.9,1.000001]
    result={}
    for outcome_id,label,field in ((0,"home","p_home"),(1,"draw","p_draw"),(2,"away","p_away")):
        bins=[]
        for lo,hi in zip(edges[:-1],edges[1:]):
            part=[r for r in rows if r.get(field) is not None and lo<=r[field]<hi]
            if part:
                bins.append({"probability_bin":f"{lo:.1f}-{min(hi,1):.1f}","matches":len(part),
                    "mean_predicted_probability":round(mean(part,field),4),
                    "observed_outcome_pct":round(100*sum(r["actual_outcome"]==outcome_id for r in part)/len(part),2)})
        result[label]=bins
    return result

def outcome_reliability_by_league(details):
    leagues=sorted({r["league"] for arr in details.values() for r in arr})
    return {league:{model:outcome_reliability([r for r in arr if r["league"]==league])
        for model,arr in details.items()} for league in leagues}

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--workbook",default=str(DEFAULT_WORKBOOK))
    ap.add_argument("--min-league-window",type=int,default=20)
    args=ap.parse_args()
    rows=load_matches(Path(args.workbook))
    validate_unique_matches([{"date":r["date"].isoformat(),"league":r["league"],"home":r["home"],"away":r["away"]} for r in rows])
    summary,details=evaluate(rows)
    all_dates=sorted({r["date"] for arr in details.values() for r in arr})
    chunks=[]
    for i in range(WINDOWS):
        lo=(len(all_dates)*i)//WINDOWS
        hi=(len(all_dates)*(i+1))//WINDOWS
        chunks.append(all_dates[lo:hi])
    # The split is by unique target dates, so every match on a date stays in one window.
    windows=[]
    expected_leagues=["Premier League","La Liga","Bundesliga","Serie A","Ligue 1"]
    for i,dates in enumerate(chunks,1):
        ds={str(x) for x in dates}
        by_model={m:[r for r in arr if r["date"] in ds] for m,arr in details.items()}
        leagues=expected_leagues
        windows.append({"window":i,"start":min(ds) if ds else None,"end":max(ds) if ds else None,
          "models":{m:metric_block(a) for m,a in by_model.items()},
          "by_league":{lg:{m:metric_block([r for r in a if r["league"]==lg]) for m,a in by_model.items()} for lg in leagues},
          "league_window_minimums_met":all(len([r for r in by_model["form"] if r["league"]==lg])>=args.min_league_window for lg in leagues)})
    comparisons={}
    for challenger in ("xg","harman50"):
        comparisons[f"{challenger}_minus_form_logloss"]=bootstrap_delta(details[challenger],details["form"],key="log_loss")
        comparisons[f"{challenger}_minus_form_brier"]=bootstrap_delta(details[challenger],details["form"],key="brier")
        comparisons[f"{challenger}_minus_form_exact_hit"]=bootstrap_delta(details[challenger],details["form"],key="exact")
        comparisons[f"{challenger}_minus_form_top3_hit"]=bootstrap_delta(details[challenger],details["form"],key="top3_hit")
    output={
      "schema":"three-window-research-validation-v1",
      "created_at_utc":datetime.now(timezone.utc).isoformat(),
      "source_workbook":Path(args.workbook).name,
      "scope":"Retrospective chronological windows only; not prospective validation.",
      "method":{"windows":WINDOWS,"split":"Equal-count chronological blocks of unique target dates; same-day fixtures remain together.",
        "bootstrap_iterations":BOOTSTRAPS,"bootstrap_seed":SEED,"paired_delta":"challenger minus Form; negative is better",
        "minimum_league_window_matches":args.min_league_window},
      "overall_canonical_metrics":summary,
      "windows":windows,
      "paired_comparisons":comparisons,
      "top1_score_probability_reliability":{m:reliability(a) for m,a in details.items()},
      "one_vs_rest_1x2_reliability":{m:outcome_reliability(a) for m,a in details.items()},
      "one_vs_rest_1x2_reliability_by_league":outcome_reliability_by_league(details),
      "release_gate":{"historical_window_coverage":all(w["league_window_minimums_met"] for w in windows),
        "prospective_locks":0,"minimum_prospective_locks_required":100,
        "decision":"HOLD","reason":"Retrospective windows cannot replace prospective, timestamped forecast locks; no model is promoted."}
    }
    OUT.mkdir(exist_ok=True)
    (OUT/"three_window_validation.json").write_text(json.dumps(output,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({"overall":summary,"windows":[{"window":w["window"],"range":[w["start"],w["end"]],"minimums_met":w["league_window_minimums_met"]} for w in windows],"comparisons":comparisons,"decision":"HOLD"},ensure_ascii=False))
if __name__=="__main__": main()
