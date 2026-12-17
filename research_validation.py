#!/usr/bin/env python3
"""Three-window chronological research validation; never promotes a model."""
# Phase 1: rerun private-workbook validation after league-specific window partitioning.
from __future__ import annotations
import argparse, json, math, random
from collections import defaultdict
from datetime import date, datetime, timezone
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


def filter_details_to_period(details, start=None, end=None):
    """Filter evaluation targets after the full chronological history has been scored."""
    filtered = {}
    for model, rows in details.items():
        selected = []
        for row in rows:
            day = date.fromisoformat(str(row["date"])[:10])
            if start is not None and day < start:
                continue
            if end is not None and day > end:
                continue
            selected.append(row)
        filtered[model] = selected
    return filtered


def summarize_details(details):
    """Recompute overall metrics from the filtered evaluation targets."""
    summary = {}
    for model, rows in details.items():
        n = len(rows)
        summary[model] = {
            "matches": n,
            "log_loss": round(mean(rows, "log_loss"), 6) if n else None,
            "brier": round(mean(rows, "brier"), 6) if n else None,
            "accuracy_1x2_pct": round(100 * sum(bool(x["correct_1x2"]) for x in rows) / n, 2) if n else None,
            "exact_pct": round(100 * sum(bool(x["exact"]) for x in rows) / n, 2) if n else None,
            "top3_exact_pct": round(100 * sum(bool(x["top3_hit"]) for x in rows) / n, 2) if n else None,
            "mean_top1_score_probability": round(mean(rows, "top1_score_probability"), 6) if n else None,
            "within1_pct": round(100 * sum(bool(x["within1"]) for x in rows) / n, 2) if n else None,
        }
    return summary

def chronological_windows(details, expected_leagues, minimum=20):
    """Build three chronological windows without splitting same-day fixtures."""
    rows=details.get("form",[])
    if not rows:
        return [{lg:[] for lg in expected_leagues} for _ in range(WINDOWS)], False, {"strategy":"NO_DATES","minimum_per_league":minimum}
    by_league={}
    diagnostics={}
    for lg in expected_leagues:
        league_rows=sorted((r for r in rows if r["league"]==lg), key=lambda r:(r["date"],r["home"],r["away"]))
        date_groups=[]
        for date in sorted({r["date"] for r in league_rows}):
            date_groups.append([r for r in league_rows if r["date"]==date])
        n=len(league_rows)
        if n < WINDOWS*minimum or len(date_groups)<WINDOWS:
            by_league[lg]=[[],[],[]]
            diagnostics[lg]={"total_matches":n,"distinct_match_dates":len(date_groups),
                "required_total":WINDOWS*minimum,"total_deficit":max(0,WINDOWS*minimum-n),
                "reason":"INSUFFICIENT_MATCHES_OR_DISTINCT_DATES"}
            continue
        candidates=[]
        unconstrained=[]
        for i in range(1,len(date_groups)-1):
            for j in range(i+1,len(date_groups)):
                grouped=[date_groups[:i],date_groups[i:j],date_groups[j:]]
                sizes=tuple(sum(len(group) for group in part) for part in grouped)
                target=n/WINDOWS
                imbalance=sum((size-target)**2 for size in sizes)
                unconstrained.append((min(sizes),imbalance,i,j,sizes))
                if min(sizes)<minimum:
                    continue
                candidates.append((imbalance,i,j,sizes))
        if not candidates:
            by_league[lg]=[[],[],[]]
            best=max(unconstrained,key=lambda x:(x[0],-x[1],-x[2],-x[3])) if unconstrained else None
            diag={"total_matches":n,"distinct_match_dates":len(date_groups),
                "required_total":WINDOWS*minimum,"reason":"DATE_CLUSTER_CONSTRAINT_PREVENTS_MINIMUM",
                "date_cluster_sizes":[len(group) for group in date_groups]}
            if best:
                diag["best_unconstrained_partition"]={
                    "window_match_counts":list(best[4]),
                    "minimum_window_matches":best[0],
                    "per_window_deficit":[max(0,minimum-size) for size in best[4]],
                    "boundary_dates":[date_groups[best[2]-1][0]["date"],date_groups[best[3]-1][0]["date"]],
                    "same_day_boundary_splits":False}
            diagnostics[lg]=diag
            continue
        _,i,j,sizes=min(candidates,key=lambda x:(x[0],x[1],x[2]))
        grouped_parts=[date_groups[:i],date_groups[i:j],date_groups[j:]]
        parts=[[row for group in part for row in group] for part in grouped_parts]
        by_league[lg]=[[match_key(r) for r in part] for part in parts]
        diagnostics[lg]={"total_matches":n,"distinct_match_dates":len(date_groups),
            "window_match_counts":list(sizes),
            "ranges":[[part[0]["date"],part[-1]["date"]] for part in parts],
            "same_day_boundary_splits":[False,False]}
    feasible=all(all(diagnostics[lg].get("window_match_counts",[0,0,0])[k]>=minimum for k in range(WINDOWS)) for lg in expected_leagues)
    chunks=[{lg:by_league[lg][k] for lg in expected_leagues} for k in range(WINDOWS)]
    return chunks,feasible,{"strategy":"LEAGUE_SPECIFIC_DATE_CLUSTER_CONTIGUOUS_BALANCED" if feasible else "LEAGUE_SPECIFIC_DATE_CLUSTER_INSUFFICIENT_SAMPLE",
        "minimum_per_league":minimum,"same_day_fixtures_split":False,"league_diagnostics":diagnostics}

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
    ap.add_argument("--evaluation-from",default=None,help="Filter evaluation targets from this date; earlier rows remain training history.")
    ap.add_argument("--evaluation-to",default=None,help="Filter evaluation targets through this date; later rows remain excluded.")
    ap.add_argument("--xg-history-cutoff",default=None,help="Freeze xG model history strictly before this date; Form remains rolling. Use for a static pre-season xG prior QA track.")
    args=ap.parse_args()
    rows=load_matches(Path(args.workbook))
    validate_unique_matches([{"date":r["date"].isoformat(),"league":r["league"],"home":r["home"],"away":r["away"]} for r in rows])
    summary,details=evaluate(rows,xg_history_cutoff=args.xg_history_cutoff)
    evaluation_from=date.fromisoformat(args.evaluation_from) if args.evaluation_from else None
    evaluation_to=date.fromisoformat(args.evaluation_to) if args.evaluation_to else None
    if evaluation_from and evaluation_to and evaluation_from>evaluation_to:
        raise ValueError("--evaluation-from must not be after --evaluation-to")
    if evaluation_from or evaluation_to:
        details=filter_details_to_period(details,evaluation_from,evaluation_to)
        summary=summarize_details(details)
    expected_leagues=["Premier League","La Liga","Bundesliga","Serie A","Ligue 1"]
    chunks,partition_feasible,partition_info=chronological_windows(details,expected_leagues,args.min_league_window)
    windows=[]
    for i,league_keys in enumerate(chunks,1):
        key_sets={lg:set(keys) for lg,keys in league_keys.items()}
        by_model={m:[r for r in arr if match_key(r) in key_sets.get(r["league"],set())] for m,arr in details.items()}
        all_dates=[key[0] for keys in league_keys.values() for key in keys]
        by_league={lg:{m:metric_block([r for r in a if r["league"]==lg]) for m,a in by_model.items()} for lg in expected_leagues}
        model_minimums={m:all(by_league[lg][m]["matches"]>=args.min_league_window for lg in expected_leagues) for m in by_model}
        windows.append({"window":i,"start":min(all_dates) if all_dates else None,"end":max(all_dates) if all_dates else None,
          "league_ranges":{lg:[keys[0][0],keys[-1][0]] if keys else None for lg,keys in league_keys.items()},
          "models":{m:metric_block(a) for m,a in by_model.items()},
          "by_league":by_league,
          "model_window_minimums_met":model_minimums,
          "all_models_minimums_met":all(model_minimums.values()),
          "league_window_minimums_met":model_minimums.get("form",False)})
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
      "evaluation_period":{"from":evaluation_from.isoformat() if evaluation_from else None,"to":evaluation_to.isoformat() if evaluation_to else None,"earlier_rows_retained_as_history":bool(evaluation_from or evaluation_to)},
      "xg_history_policy":{"mode":"FROZEN_PRESEASON_PRIOR" if args.xg_history_cutoff else "ROLLING_CHRONOLOGICAL","cutoff_exclusive":args.xg_history_cutoff},
      "method":{"windows":WINDOWS,"split":"Three contiguous chronological blocks using indivisible match-date clusters; all fixtures on a date remain in one window. If date-cluster constraints cannot meet the per-league minimum, validation fails rather than splitting a date.",
        "bootstrap_iterations":BOOTSTRAPS,"bootstrap_seed":SEED,"paired_delta":"challenger minus Form; negative is better",
        "minimum_league_window_matches":args.min_league_window,"partition":partition_info},
      "overall_canonical_metrics":summary,
      "windows":windows,
      "paired_comparisons":comparisons,
      "top1_score_probability_reliability":{m:reliability(a) for m,a in details.items()},
      "one_vs_rest_1x2_reliability":{m:outcome_reliability(a) for m,a in details.items()},
      "one_vs_rest_1x2_reliability_by_league":outcome_reliability_by_league(details),
      "release_gate":{"historical_window_coverage":partition_feasible and all(w["all_models_minimums_met"] for w in windows),
        "form_window_coverage":partition_feasible and all(w["model_window_minimums_met"].get("form",False) for w in windows),
        "xg_window_coverage":partition_feasible and all(w["model_window_minimums_met"].get("xg",False) for w in windows),
        "harman50_window_coverage":partition_feasible and all(w["model_window_minimums_met"].get("harman50",False) for w in windows),
        "prospective_locks":None,"prospective_lock_status":"NOT_QUERIED_BY_THIS_OFFLINE_SCRIPT","minimum_prospective_locks_required":100,
        "decision":"HOLD","reason":"Every model must independently meet the three-window minimum; retrospective windows cannot replace prospective, timestamped forecast locks."}
    }
    OUT.mkdir(exist_ok=True)
    (OUT/"three_window_validation.json").write_text(json.dumps(output,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({"overall":summary,"windows":[{"window":w["window"],"range":[w["start"],w["end"]],"league_counts":{lg:w["by_league"][lg]["form"]["matches"] for lg in expected_leagues},"minimums_met":w["league_window_minimums_met"]} for w in windows],"partition":partition_info,"comparisons":comparisons,"decision":"HOLD"},ensure_ascii=False))
if __name__=="__main__": main()
