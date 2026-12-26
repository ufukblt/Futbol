#!/usr/bin/env python3
"""Form-only retrospective validation on an isolated OpenFootball results cohort."""
from __future__ import annotations
import argparse,csv,json,math
from collections import defaultdict,deque
from datetime import date
from pathlib import Path
from offline_model_engine import normalize_name,summarize,brier,outcome
from research_validation import metric_block,match_key

LEAGUES=["Premier League","La Liga","Bundesliga","Serie A","Ligue 1"]
WINDOW=5
MIN_HISTORY=3
MIN_LAMBDA=0.15
MAX_LAMBDA=4.0
WINDOWS=3

def load_results(path, with_audit=False):
    rows=[]
    source_rows=0
    excluded_awarded=0
    excluded_unverified_status=0
    with Path(path).open(encoding="utf-8-sig",newline="") as f:
        reader=csv.DictReader(f)
        has_status_column="result_status" in (reader.fieldnames or [])
        for r in reader:
            if r.get("league") not in LEAGUES: continue
            source_rows += 1
            status=(r.get("result_status") or "").strip().upper()
            if has_status_column and status == "AWARDED":
                excluded_awarded += 1
                continue
            if has_status_column and status != "FINAL":
                excluded_unverified_status += 1
                continue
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
    audit={"source_rows":source_rows,"matches_loaded":len(rows),
           "matches_excluded_awarded":excluded_awarded,
           "matches_excluded_unverified_result_status":excluded_unverified_status}
    return (rows,audit) if with_audit else rows

def chronological_windows(details, expected_leagues, minimum=20):
    """Three contiguous date-cluster windows using prefix sums (O(D²), no date splits)."""
    rows=details.get("form",[])
    if not rows:
        return [{lg:[] for lg in expected_leagues} for _ in range(WINDOWS)],False,{"strategy":"NO_DATES","minimum_per_league":minimum}
    by_league={}
    diagnostics={}
    for league in expected_leagues:
        league_rows=sorted((r for r in rows if r["league"]==league),key=lambda r:(r["date"],r["home"],r["away"]))
        grouped=defaultdict(list)
        for row in league_rows:
            grouped[row["date"]].append(row)
        dates=sorted(grouped)
        date_groups=[grouped[d] for d in dates]
        n=len(league_rows); dcount=len(date_groups)
        if n<WINDOWS*minimum or dcount<WINDOWS:
            by_league[league]=[[],[],[]]
            diagnostics[league]={"total_matches":n,"distinct_match_dates":dcount,
                "required_total":WINDOWS*minimum,"total_deficit":max(0,WINDOWS*minimum-n),
                "reason":"INSUFFICIENT_MATCHES_OR_DISTINCT_DATES"}
            continue
        prefix=[0]
        for group in date_groups:
            prefix.append(prefix[-1]+len(group))
        target=n/WINDOWS
        best=None
        for i in range(1,dcount-1):
            for j in range(i+1,dcount):
                sizes=(prefix[i],prefix[j]-prefix[i],prefix[dcount]-prefix[j])
                if min(sizes)<minimum:
                    continue
                imbalance=sum((size-target)**2 for size in sizes)
                candidate=(imbalance,i,j,sizes)
                if best is None or candidate[:3]<best[:3]:
                    best=candidate
        if best is None:
            by_league[league]=[[],[],[]]
            diagnostics[league]={"total_matches":n,"distinct_match_dates":dcount,
                "required_total":WINDOWS*minimum,"reason":"DATE_CLUSTER_CONSTRAINT_PREVENTS_MINIMUM"}
            continue
        _,i,j,sizes=best
        grouped_parts=(date_groups[:i],date_groups[i:j],date_groups[j:])
        parts=[[row for group in part for row in group] for part in grouped_parts]
        by_league[league]=[[match_key(row) for row in part] for part in parts]
        diagnostics[league]={"total_matches":n,"distinct_match_dates":dcount,
            "window_match_counts":list(sizes),
            "ranges":[[part[0]["date"],part[-1]["date"]] for part in parts],
            "same_day_boundary_splits":[False,False]}
    feasible=all(all(diagnostics[league].get("window_match_counts",[0,0,0])[k]>=minimum for k in range(WINDOWS)) for league in expected_leagues)
    chunks=[{league:by_league[league][k] for league in expected_leagues} for k in range(WINDOWS)]
    return chunks,feasible,{"strategy":"LEAGUE_SPECIFIC_DATE_CLUSTER_CONTIGUOUS_BALANCED" if feasible else "LEAGUE_SPECIFIC_DATE_CLUSTER_INSUFFICIENT_SAMPLE",
        "minimum_per_league":minimum,"same_day_fixtures_split":False,"league_diagnostics":diagnostics}

def evaluate_form_only(rows):
    """Exact Form-engine semantics, computed in one chronological pass.

    Every fixture on a date is scored against history strictly before that date.
    Team last-five and league baselines are updated only after the whole date
    cluster is scored, avoiding same-day leakage while keeping runtime linear.
    """
    by_date=defaultdict(list)
    for row in rows: by_date[row["date"]].append(row)
    team_history=defaultdict(lambda:deque(maxlen=WINDOW))
    league_totals=defaultdict(lambda:[0.0,0.0,0])
    scored=[]
    for match_date in sorted(by_date):
        todays=sorted(by_date[match_date],key=lambda r:(r["league"],r["home"],r["away"]))
        for target in todays:
            league=target["league"]; total=league_totals[league]
            if total[2]<1: continue
            home_key=target.get("home_key",normalize_name(target["home"]))
            away_key=target.get("away_key",normalize_name(target["away"]))
            home_rows=team_history[(league,home_key)]
            away_rows=team_history[(league,away_key)]
            if len(home_rows)<MIN_HISTORY or len(away_rows)<MIN_HISTORY: continue
            home_base=total[0]/total[2]; away_base=total[1]/total[2]
            if home_base<=0 or away_base<=0: continue
            home_for=sum(x[0] for x in home_rows)/len(home_rows)
            home_against=sum(x[1] for x in home_rows)/len(home_rows)
            away_for=sum(x[0] for x in away_rows)/len(away_rows)
            away_against=sum(x[1] for x in away_rows)/len(away_rows)
            lambda_home=min(MAX_LAMBDA,max(MIN_LAMBDA,home_for*away_against/home_base))
            lambda_away=min(MAX_LAMBDA,max(MIN_LAMBDA,away_for*home_against/away_base))
            prediction=summarize(lambda_home,lambda_away)
            probabilities=[prediction["p_home"],prediction["p_draw"],prediction["p_away"]]
            actual=outcome(target["hg"],target["ag"])
            actual_score=f'{int(target["hg"])}-{int(target["ag"])}'
            exact=prediction["score"]==actual_score
            predicted_home,predicted_away=map(int,prediction["score"].split("-"))
            top3_hit=actual_score in {x["score"] for x in prediction["top3"]}
            scored.append({"date":match_date.isoformat(),"league":league,
                "home":target["home"],"away":target["away"],"actual_score":actual_score,
                "log_loss":-math.log(max(probabilities[actual],1e-12)),
                "brier":brier(probabilities,actual),
                "correct_1x2":max(range(3),key=probabilities.__getitem__)==actual,
                "p_home":probabilities[0],"p_draw":probabilities[1],"p_away":probabilities[2],
                "actual_outcome":actual,"exact":exact,"top3_hit":top3_hit,
                "top1_score_probability":prediction["score_probability"],
                "within1":abs(predicted_home-target["hg"])<=1 and abs(predicted_away-target["ag"])<=1})
        for target in todays:
            league=target["league"]
            home_key=target.get("home_key",normalize_name(target["home"]))
            away_key=target.get("away_key",normalize_name(target["away"]))
            hg,ag=target["hg"],target["ag"]
            team_history[(league,home_key)].append((hg,ag))
            team_history[(league,away_key)].append((ag,hg))
            league_totals[league][0]+=hg
            league_totals[league][1]+=ag
            league_totals[league][2]+=1
    n=len(scored)
    summary={"form":{"matches":n,
        "log_loss":round(sum(x["log_loss"] for x in scored)/n,6) if n else None,
        "brier":round(sum(x["brier"] for x in scored)/n,6) if n else None,
        "accuracy_1x2_pct":round(100*sum(bool(x["correct_1x2"]) for x in scored)/n,2) if n else None,
        "exact_pct":round(100*sum(bool(x["exact"]) for x in scored)/n,2) if n else None,
        "top3_exact_pct":round(100*sum(bool(x["top3_hit"]) for x in scored)/n,2) if n else None,
        "mean_top1_score_probability":round(sum(x["top1_score_probability"] for x in scored)/n,6) if n else None,
        "within1_pct":round(100*sum(bool(x["within1"]) for x in scored)/n,2) if n else None}}
    return summary,{"form":scored}

def validate(path,minimum=20):
    rows,load_audit=load_results(path,with_audit=True)
    summary,details=evaluate_form_only(rows)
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
    return {"schema":"openfootball-form-only-validation-v2","source_file":Path(path).name,
        "matches_loaded":len(rows),"source_rows":load_audit["source_rows"],
        "matches_excluded_awarded":load_audit["matches_excluded_awarded"],
        "matches_excluded_unverified_result_status":load_audit["matches_excluded_unverified_result_status"],
        "scope":"OpenFootball scores only; Form model only; awarded/unverified results excluded; no xG/Harman; no canonical workbook writes",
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
