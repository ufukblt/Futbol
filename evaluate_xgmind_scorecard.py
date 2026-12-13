#!/usr/bin/env python3
"""Independent, read-only scorecard for locked XG-only forecasts and post-match audits."""
from __future__ import annotations
import argparse, csv, json, math, random
from collections import defaultdict, Counter
from datetime import datetime, timezone
from pathlib import Path
from forecast_locker import canonical, utc

ROOT = Path(__file__).resolve().parent
LOCKS = ROOT / "forecast_locks"
AUDITS = ROOT / "post_match_audits"
OUT = ROOT / "xgmind_scorecard"
SEED = 20261213

def sha256_payload(record, field):
    import hashlib
    body = dict(record)
    body.pop(field, None)
    return hashlib.sha256(canonical(body)).hexdigest()

def parse_score(value):
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError("actual goals must be non-negative integers")
    return value

def poisson_pmf(lam, goals):
    return math.exp(-lam + goals * math.log(lam) - math.lgamma(goals + 1))

def validate_lock(lock):
    required = ("forecast_id", "created_at_utc", "kickoff_utc", "input_cutoff_utc",
                "source_event_id", "predictions", "record_sha256")
    missing = [k for k in required if lock.get(k) is None]
    if missing:
        raise ValueError("LOCK_MISSING_" + "_".join(missing))
    if sha256_payload(lock, "record_sha256") != lock["record_sha256"]:
        raise ValueError("LOCK_HASH_MISMATCH")
    created, cutoff, kickoff = (utc(lock[k]) for k in
                                ("created_at_utc", "input_cutoff_utc", "kickoff_utc"))
    locked_at = utc(lock["locked_at_utc"]) if lock.get("locked_at_utc") else created
    if not (created < kickoff and cutoff < kickoff and locked_at < kickoff):
        raise ValueError("NOT_A_GENUINE_PREMATCH_LOCK")
    if cutoff > created:
        raise ValueError("INPUT_CUTOFF_AFTER_FORECAST_CREATION")
    if not str(lock.get("model_version", "")).startswith("xgmind"):
        raise ValueError("NOT_XGMIND_MODEL_VERSION")
    xg = (lock.get("predictions") or {}).get("xg")
    if not isinstance(xg, dict):
        raise ValueError("XG_TRACK_UNAVAILABLE")
    for key in ("lambda_home", "lambda_away", "score", "top3", "p_home", "p_draw", "p_away"):
        if xg.get(key) is None:
            raise ValueError("XG_PREDICTION_MISSING_" + key.upper())
    lh, la = float(xg["lambda_home"]), float(xg["lambda_away"])
    if not (math.isfinite(lh) and math.isfinite(la) and 0 < lh <= 10 and 0 < la <= 10):
        raise ValueError("INVALID_XG_LAMBDA")
    probs = [float(xg[k]) for k in ("p_home", "p_draw", "p_away")]
    if any(not math.isfinite(p) or p < 0 or p > 1 for p in probs) or abs(sum(probs)-1) > 0.002:
        raise ValueError("INVALID_1X2_PROBABILITIES")
    if not isinstance(xg["top3"], list) or len(xg["top3"]) < 3:
        raise ValueError("INVALID_TOP3")
    return xg

def validate_audit(audit, lock):
    if audit.get("forecast_id") != lock.get("forecast_id"):
        raise ValueError("AUDIT_FORECAST_ID_MISMATCH")
    if audit.get("locked_record_sha256") != lock.get("record_sha256"):
        raise ValueError("AUDIT_LOCK_HASH_MISMATCH")
    if sha256_payload(audit, "audit_sha256") != audit.get("audit_sha256"):
        raise ValueError("AUDIT_HASH_MISMATCH")
    actual = audit.get("actual_result") or {}
    if str(actual.get("source_event_id")) != str(lock.get("source_event_id")):
        raise ValueError("RESULT_EVENT_ID_MISMATCH")
    if not actual.get("source"):
        raise ValueError("RESULT_SOURCE_MISSING")
    audited_at = utc(audit["audited_at_utc"])
    if audited_at < utc(lock["kickoff_utc"]):
        raise ValueError("RESULT_AUDITED_BEFORE_KICKOFF")
    return parse_score(actual.get("home")), parse_score(actual.get("away")), str(actual["source"])

def score_one(lock, audit, xg):
    hg, ag, result_source = validate_audit(audit, lock)
    lh, la = float(xg["lambda_home"]), float(xg["lambda_away"])
    # Full-support independent Poisson score probability; no artificial 0-10 truncation.
    score_nll = -(math.log(max(poisson_pmf(lh, hg), 1e-300)) +
                  math.log(max(poisson_pmf(la, ag), 1e-300)))
    predicted = str(xg["score"])
    actual_score = f"{hg}-{ag}"
    top3_scores = {str(item.get("score")) for item in xg["top3"] if isinstance(item, dict)}
    probs = [float(xg[k]) for k in ("p_home", "p_draw", "p_away")]
    outcome = 0 if hg > ag else (1 if hg == ag else 2)
    logloss = -math.log(max(probs[outcome], 1e-15))
    target = [1.0 if i == outcome else 0.0 for i in range(3)]
    brier = sum((p-y)**2 for p,y in zip(probs,target))
    return {
        "forecast_id": lock["forecast_id"], "date": utc(lock["kickoff_utc"]).date().isoformat(),
        "league": lock.get("league"), "home": lock.get("home"), "away": lock.get("away"),
        "predicted_score": predicted, "actual_score": actual_score,
        "lambda_home": lh, "lambda_away": la, "actual_home_goals": hg, "actual_away_goals": ag,
        "score_nll": score_nll, "top1_hit": int(predicted == actual_score),
        "top3_hit": int(actual_score in top3_scores), "result_logloss": logloss,
        "result_brier": brier, "home_goal_abs_error": abs(lh-hg),
        "away_goal_abs_error": abs(la-ag), "result_source": result_source,
        "model_version": lock.get("model_version"),
        "xg_freshness_status": (lock.get("data_quality") or {}).get("xg_freshness_status", "UNKNOWN")
    }

def mean(values):
    return sum(values)/len(values) if values else None

def summarize(rows):
    n = len(rows)
    if not n:
        return {"matches": 0}
    return {
        "matches": n, "dates": len({r["date"] for r in rows}),
        "score_nll": mean([r["score_nll"] for r in rows]),
        "exact_top1_pct": 100*mean([r["top1_hit"] for r in rows]),
        "top3_coverage_pct": 100*mean([r["top3_hit"] for r in rows]),
        "result_logloss": mean([r["result_logloss"] for r in rows]),
        "result_brier": mean([r["result_brier"] for r in rows]),
        "home_goal_mae": mean([r["home_goal_abs_error"] for r in rows]),
        "away_goal_mae": mean([r["away_goal_abs_error"] for r in rows]),
        "mean_team_goal_mae": mean([r["home_goal_abs_error"] + r["away_goal_abs_error"] for r in rows])/2,
    }

def cluster_bootstrap(rows, iterations=10000, seed=SEED):
    """Date-cluster bootstrap; dates, not individual matches, are the resampling unit."""
    dates = sorted({r["date"] for r in rows})
    if len(dates) < 2:
        return {"method": "date_cluster_bootstrap", "clusters": len(dates),
                "iterations": 0, "intervals_95": None,
                "warning": "At least two independent match dates are required."}
    by_date = defaultdict(list)
    for row in rows:
        by_date[row["date"]].append(row)
    rng = random.Random(seed)
    metric_names = ("score_nll", "exact_top1_pct", "top3_coverage_pct",
                    "result_logloss", "result_brier", "mean_team_goal_mae")
    draws = {name: [] for name in metric_names}
    for _ in range(iterations):
        sample_dates = [rng.choice(dates) for _ in dates]
        sample = [row for day in sample_dates for row in by_date[day]]
        stats = summarize(sample)
        for name in metric_names:
            value = stats.get(name)
            if value is not None: draws[name].append(value)
    intervals = {}
    for name, values in draws.items():
        values.sort()
        if values:
            intervals[name] = {"lower": values[int(0.025*(len(values)-1))],
                               "upper": values[int(0.975*(len(values)-1))]}
    return {"method": "date_cluster_bootstrap", "clusters": len(dates),
            "iterations": iterations, "seed": seed, "intervals_95": intervals}

def evaluate(lock_root=LOCKS, audit_root=AUDITS, out_root=OUT, iterations=10000):
    lock_root, audit_root, out_root = Path(lock_root), Path(audit_root), Path(out_root)
    audits = {}
    for path in sorted(audit_root.glob("*.json")) if audit_root.exists() else []:
        if path.name == "latest_run.json": continue
        try:
            item = json.loads(path.read_text(encoding="utf-8"))
            audits[str(item.get("forecast_id"))] = item
        except Exception:
            continue
    rows, excluded = [], []
    lock_files = [p for p in sorted(lock_root.glob("*.json")) if p.name != "latest_run.json"] if lock_root.exists() else []
    if lock_root.exists():
        for path in lock_files:
            if path.name == "latest_run.json": continue
            try:
                lock = json.loads(path.read_text(encoding="utf-8"))
                xg = validate_lock(lock)
                audit = audits.get(str(lock.get("forecast_id")))
                if audit is None: raise ValueError("RESULT_NOT_AVAILABLE")
                rows.append(score_one(lock, audit, xg))
            except Exception as exc:
                excluded.append({"file": path.name, "reason": str(exc)})
    rows.sort(key=lambda r:(r["date"],r["league"] or "",r["home"] or "",r["away"] or ""))
    overall = summarize(rows)
    by_league = {league: summarize([r for r in rows if r["league"] == league])
                 for league in sorted({r["league"] for r in rows if r["league"]})}
    by_freshness = {label: summarize([r for r in rows if r["xg_freshness_status"] == label])
                    for label in sorted({r["xg_freshness_status"] for r in rows})}
    report = {
        "schema": "xgmind-independent-scorecard-v1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "policy": "Only integrity-verified immutable pre-kickoff locks with matching post-kickoff result audits are scored. No draft forecasts, late locks, missing results, or modified records are included.",
        "model_track": "predictions.xg only",
        "status": "SCORING_ACTIVE" if rows else ("NO_VALID_MATCHES" if lock_files else "NO_ELIGIBLE_XGMIND_LOCKS"),
        "lock_files_seen": len(lock_files),
        "overall": overall, "by_league": by_league, "by_freshness": by_freshness,
        "uncertainty": cluster_bootstrap(rows, iterations=iterations),
        "excluded_count": len(excluded),
        "excluded_reasons": dict(sorted(Counter(x["reason"] for x in excluded).items())),
        "scored_forecasts": len(rows)
    }
    out_root.mkdir(parents=True, exist_ok=True)
    (out_root/"latest_scorecard.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    (out_root/"excluded_records.json").write_text(json.dumps(excluded,ensure_ascii=False,indent=2),encoding="utf-8")
    with (out_root/"match_level_scores.csv").open("w",newline="",encoding="utf-8-sig") as f:
        if rows:
            writer=csv.DictWriter(f,fieldnames=list(rows[0]))
            writer.writeheader(); writer.writerows(rows)
        else:
            f.write("")
    return report

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--locks",default=str(LOCKS))
    ap.add_argument("--audits",default=str(AUDITS))
    ap.add_argument("--out",default=str(OUT))
    ap.add_argument("--bootstrap-iterations",type=int,default=10000)
    args=ap.parse_args()
    result=evaluate(args.locks,args.audits,args.out,args.bootstrap_iterations)
    print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__ == "__main__":
    main()
