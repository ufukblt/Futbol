#!/usr/bin/env python3
"""Read-only scoring of hash-verified pre-match locks against post-match audits."""
from __future__ import annotations
import argparse, hashlib, json, math, random
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

MODELS = ("xg", "form", "harman50")
MAX_GOALS = 10

def canonical(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()

def utc(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("missing_timestamp")
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        raise ValueError("timezone_naive_timestamp")
    return dt.astimezone(timezone.utc)

def finite(value):
    try:
        return math.isfinite(float(value))
    except (TypeError, ValueError):
        return False

def hash_ok(record, field):
    digest = record.get(field)
    body = dict(record)
    body.pop(field, None)
    return bool(digest) and hashlib.sha256(canonical(body)).hexdigest() == digest

def score_tuple(value):
    if not isinstance(value, str) or "-" not in value:
        raise ValueError("invalid_score_string")
    h, a = value.split("-", 1)
    if not (h.isdigit() and a.isdigit()):
        raise ValueError("invalid_score_string")
    return int(h), int(a)

def score_grid(lh, la):
    if not (finite(lh) and finite(la) and 0 < float(lh) <= 8 and 0 < float(la) <= 8):
        raise ValueError("invalid_lambda")
    def pmf(lam, k):
        return math.exp(-lam) * lam**k / math.factorial(k)
    raw = {(h, a): pmf(float(lh), h) * pmf(float(la), a)
           for h in range(MAX_GOALS + 1) for a in range(MAX_GOALS + 1)}
    total = sum(raw.values())
    return {key: value / total for key, value in raw.items()}

def score_prediction(pred, actual_h, actual_a):
    grid = score_grid(pred.get("lambda_home"), pred.get("lambda_away"))
    actual = (actual_h, actual_a)
    if actual not in grid:
        raise ValueError("actual_score_outside_grid")
    probs = [pred.get("p_home"), pred.get("p_draw"), pred.get("p_away")]
    if not all(finite(p) and 0 <= float(p) <= 1 for p in probs):
        raise ValueError("invalid_1x2_probabilities")
    if abs(sum(map(float, probs)) - 1) > .002:
        raise ValueError("unnormalized_1x2_probabilities")
    expected = [sum(v for (h,a),v in grid.items() if h>a),
                sum(v for (h,a),v in grid.items() if h==a),
                sum(v for (h,a),v in grid.items() if h<a)]
    if any(abs(float(probs[i])-expected[i]) > .002 for i in range(3)):
        raise ValueError("1x2_probability_lambda_mismatch")
    top1 = score_tuple(pred.get("score"))
    top1p = pred.get("score_probability")
    if not finite(top1p) or abs(float(top1p)-grid.get(top1,0)) > .002:
        raise ValueError("top1_probability_lambda_mismatch")
    top3 = pred.get("top3")
    if not isinstance(top3, list) or not top3:
        raise ValueError("missing_top3")
    top3_scores = {score_tuple(x.get("score")) for x in top3 if isinstance(x,dict)}
    outcome = 0 if actual_h > actual_a else (1 if actual_h == actual_a else 2)
    onehot = [1 if i == outcome else 0 for i in range(3)]
    lh, la = float(pred["lambda_home"]), float(pred["lambda_away"])
    return {
        "score_grid_nll": -math.log(max(grid[actual],1e-15)),
        "1x2_log_loss": -math.log(max(float(probs[outcome]),1e-15)),
        "1x2_brier": sum((float(probs[i])-onehot[i])**2 for i in range(3)),
        "correct_1x2": max(range(3),key=lambda i:float(probs[i])) == outcome,
        "exact_top1": top1 == actual, "top3_hit": actual in top3_scores,
        "top1_score_probability": float(top1p),
        "home_goal_abs_error": abs(lh-actual_h), "away_goal_abs_error": abs(la-actual_a)
    }

def summarize(rows):
    n=len(rows)
    if not n: return {"matches":0,"status":"NO_ELIGIBLE_MATCHES"}
    avg=lambda key: sum(float(r[key]) for r in rows)/n
    return {
        "matches":n, "score_grid_nll":round(avg("score_grid_nll"),6),
        "1x2_log_loss":round(avg("1x2_log_loss"),6), "1x2_brier":round(avg("1x2_brier"),6),
        "1x2_accuracy_pct":round(100*sum(r["correct_1x2"] for r in rows)/n,2),
        "exact_score_top1_pct":round(100*sum(r["exact_top1"] for r in rows)/n,2),
        "exact_score_top3_coverage_pct":round(100*sum(r["top3_hit"] for r in rows)/n,2),
        "mean_top1_score_probability":round(avg("top1_score_probability"),6),
        "home_goal_mae":round(avg("home_goal_abs_error"),6),
        "away_goal_mae":round(avg("away_goal_abs_error"),6)
    }

def cluster_bootstrap(rows, left, right, repetitions=10000, seed=20261213):
    paired=[r for r in rows if left in r["models"] and right in r["models"]]
    dates=sorted({r["date"] for r in paired})
    if len(dates)<2:
        return {"paired_matches":len(paired),"date_clusters":len(dates),"status":"INSUFFICIENT_DATE_CLUSTERS"}
    grouped=defaultdict(list)
    for row in paired: grouped[row["date"]].append(row)
    diff=lambda row: row["models"][left]["score_grid_nll"]-row["models"][right]["score_grid_nll"]
    observed=sum(diff(r) for r in paired)/len(paired)
    rng=random.Random(seed); samples=[]
    for _ in range(repetitions):
        chosen=[rng.choice(dates) for _ in dates]
        vals=[diff(r) for d in chosen for r in grouped[d]]
        samples.append(sum(vals)/len(vals))
    samples.sort()
    lo=samples[int(.025*(len(samples)-1))]
    hi=samples[int(.975*(len(samples)-1))]
    return {"paired_matches":len(paired),"date_clusters":len(dates),
            "mean_nll_difference_left_minus_right":round(observed,6),
            "cluster_bootstrap_95pct_ci":[round(lo,6),round(hi,6)],
            "interpretation":"left_better" if hi<0 else ("right_better" if lo>0 else "no_clear_difference"),
            "repetitions":repetitions,"seed":seed}

def evaluate(lock_root="forecast_locks", audit_root="post_match_audits", now=None, bootstrap_repetitions=10000):
    now=now or datetime.now(timezone.utc)
    locks,audits=Path(lock_root),Path(audit_root)
    audit_by_id={}
    for path in sorted(audits.glob("*.json")) if audits.exists() else []:
        if path.name=="latest_run.json": continue
        try:
            item=json.loads(path.read_text(encoding="utf-8"))
            audit_by_id[str(item.get("forecast_id"))]=item
        except Exception: pass
    counts=Counter(); scored={m:[] for m in MODELS}; fixtures=[]
    if not locks.exists():
        return {"schema":"xg-only-independent-evaluation-v1","status":"NO_LOCK_DIRECTORY",
                "generated_at_utc":now.isoformat(),"counts":{},"models":{m:summarize([]) for m in MODELS}}
    for path in sorted(locks.glob("*.json")):
        if path.name=="latest_run.json": continue
        try: lock=json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            counts["invalid_lock_json"]+=1; continue
        fid=str(lock.get("forecast_id") or path.stem)
        if not hash_ok(lock,"record_sha256"):
            counts["lock_hash_fail"]+=1; continue
        try:
            created,cutoff,kickoff,locked=map(utc,(lock.get("created_at_utc"),lock.get("input_cutoff_utc"),
                                                    lock.get("kickoff_utc"),lock.get("locked_at_utc")))
        except Exception as exc:
            counts[str(exc)]+=1; continue
        if not (created<=cutoff<kickoff and locked<kickoff):
            counts["invalid_pre_kickoff_chronology"]+=1; continue
        audit=audit_by_id.get(fid)
        if not audit:
            counts["awaiting_result_audit"]+=1; continue
        if not hash_ok(audit,"audit_sha256"):
            counts["audit_hash_fail"]+=1; continue
        if audit.get("locked_record_sha256")!=lock.get("record_sha256"):
            counts["audit_lock_hash_mismatch"]+=1; continue
        try:
            audited_at=utc(audit.get("audited_at_utc"))
            if audited_at<kickoff:
                raise ValueError("audit_before_kickoff")
            actual=audit.get("actual_result") or {}
            if not actual.get("source") or not actual.get("source_event_id") or not actual.get("source_snapshot_created_at_utc"):
                raise ValueError("outcome_source_provenance_missing")
            if actual.get("source")!="ESPN":
                raise ValueError("unexpected_outcome_source")
            if str(actual.get("source_event_id"))!=str(lock.get("source_event_id")):
                raise ValueError("outcome_event_id_mismatch")
            outcome_snapshot=utc(actual["source_snapshot_created_at_utc"])
            if outcome_snapshot<kickoff or outcome_snapshot>audited_at:
                raise ValueError("outcome_snapshot_not_post_kickoff")
            h,a=actual.get("home"),actual.get("away")
            if not (finite(h) and finite(a) and float(h).is_integer() and float(a).is_integer()
                    and 0<=float(h)<=30 and 0<=float(a)<=30):
                raise ValueError("invalid_actual_score")
            h,a=int(float(h)),int(float(a))
        except Exception as exc:
            counts[str(exc)]+=1; continue
        predictions=lock.get("predictions") or {}
        row={"forecast_id":fid,"date":kickoff.date().isoformat(),"models":{}}
        for model in MODELS:
            pred=predictions.get(model)
            if pred is None: continue
            try:
                metrics=score_prediction(pred,h,a)
                row["models"][model]=metrics
                scored[model].append(metrics|{"date":row["date"],"forecast_id":fid})
            except Exception as exc:
                counts[f"invalid_{model}_prediction:{exc}"]+=1
        if "xg" in row["models"]:
            counts["eligible_xg_forecasts"]+=1
            fixtures.append({"forecast_id":fid,"kickoff_date":row["date"],"actual_score":f"{h}-{a}","models":row["models"]})
        else:
            counts["audit_joined_but_xg_unscorable"]+=1
    comparisons={"xg_vs_form":cluster_bootstrap(fixtures,"xg","form",bootstrap_repetitions),
                 "xg_vs_harman50":cluster_bootstrap(fixtures,"xg","harman50",bootstrap_repetitions)}
    return {"schema":"xg-only-independent-evaluation-v1",
            "status":"READY_FOR_REVIEW" if counts["eligible_xg_forecasts"] else "NO_ELIGIBLE_XG_OUTCOMES_YET",
            "generated_at_utc":now.isoformat(),"read_only":True,
            "eligibility_rule":"hash-verified immutable pre-kickoff lock + hash-verified post-kickoff outcome with source provenance",
            "counts":dict(counts),"models":{m:summarize(scored[m]) for m in MODELS},
            "paired_date_cluster_comparisons":comparisons,"fixtures":fixtures,
            "limitations":["Draft forecasts are excluded.","Form, xG and Harman50 remain separate.","No model promotion is performed."]}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--locks",default="forecast_locks"); p.add_argument("--audits",default="post_match_audits")
    p.add_argument("--out",default="xg_only_evaluation.json"); p.add_argument("--bootstrap-repetitions",type=int,default=10000)
    a=p.parse_args()
    report=evaluate(a.locks,a.audits,bootstrap_repetitions=a.bootstrap_repetitions)
    Path(a.out).write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({"status":report["status"],"counts":report["counts"],"models":report["models"],"output":a.out},ensure_ascii=False))
if __name__=="__main__": main()
