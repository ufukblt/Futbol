#!/usr/bin/env python3
"""Score eligible XG Mind prior features as a separate, non-locked xG model."""
from __future__ import annotations

import argparse
import csv
import json
import math
from collections import Counter
from datetime import date, datetime, timezone
from pathlib import Path

from collect_xgmind_archive import parse_utc
MAX_GOALS = 10


def poisson(lam, k):
    return math.exp(-lam) * lam ** k / math.factorial(k)


def summarize(lh, la):
    grid = [(h, a, poisson(lh, h) * poisson(la, a))
            for h in range(MAX_GOALS + 1) for a in range(MAX_GOALS + 1)]
    total = sum(p for _, _, p in grid)
    dist = [(h, a, p / total) for h, a, p in grid]
    p_home = sum(p for h, a, p in dist if h > a)
    p_draw = sum(p for h, a, p in dist if h == a)
    p_away = max(0.0, 1.0 - p_home - p_draw)
    best = max(dist, key=lambda x: x[2])
    top3 = sorted(dist, key=lambda x: x[2], reverse=True)[:3]
    return {
        "lambda_home": round(lh, 4), "lambda_away": round(la, 4),
        "p_home": round(p_home, 6), "p_draw": round(p_draw, 6),
        "p_away": round(p_away, 6), "score": f"{best[0]}-{best[1]}",
        "score_probability": round(best[2], 6),
        "top3": [{"score": f"{h}-{a}", "p": round(p, 6)} for h, a, p in top3],
    }

REQUIRED_PRIORS = {
    "fixture_id", "league", "kickoff_utc", "input_cutoff_utc",
    "xg_snapshot_retrieved_utc", "xg_source_sha256", "xg_license",
    "home_prior_xg_for_avg10", "home_prior_xg_against_avg10",
    "away_prior_xg_for_avg10", "away_prior_xg_against_avg10",
    "home_prior_valid_matches", "away_prior_valid_matches",
    "home_latest_xg_match_date", "away_latest_xg_match_date",
    "home_xg_age_days", "away_xg_age_days", "eligibility",
}


def as_float(row, key):
    value = float(row[key])
    if not math.isfinite(value) or value < 0:
        raise ValueError(f"invalid non-negative numeric field: {key}")
    return value


def score_rows(prior_rows, source_manifest, max_xg_age_days=45):
    if source_manifest.get("license") != "CC BY 4.0":
        raise ValueError("XG Mind source licence is not approved")
    baseline = source_manifest.get("league_xg_baselines", {})
    if not baseline:
        by_league = source_manifest.get("by_league", {})
        baseline = {"source": "XG Mind public CC BY 4.0 archive",
                    "retrieved_at_utc": source_manifest["retrieved_at_utc"],
                    "source_sha256": source_manifest["source_sha256"],
                    "values": {league: {"avg_xg_home": item.get("avg_xg_home"),
                                        "avg_xg_away": item.get("avg_xg_away")}
                               for league, item in by_league.items()}}
    if baseline.get("source") != "XG Mind public CC BY 4.0 archive":
        raise ValueError("XG Mind baseline source is missing or unapproved")
    baseline_at = parse_utc(baseline["retrieved_at_utc"])
    baseline_sha = baseline["source_sha256"]
    team_snapshot_at = parse_utc(source_manifest.get("source_snapshot_retrieved_utc") or source_manifest["retrieved_at_utc"])
    team_source_sha = source_manifest.get("source_raw_sha256") or source_manifest.get("source_sha256")
    if len(str(baseline_sha)) != 64:
        raise ValueError("XG Mind baseline SHA-256 is invalid")

    forecasts, held = [], Counter()
    seen_fixtures = set()
    for row in prior_rows:
        status = row.get("eligibility")
        if status not in {"ELIGIBLE_BOOTSTRAP_XG", "ELIGIBLE_LAGGED_XG"}:
            held[status or "MISSING_STATUS"] += 1
            continue
        row = dict(row)
        row.setdefault("xg_snapshot_retrieved_utc", row.get("snapshot_retrieved_utc", ""))
        row.setdefault("xg_source_sha256", row.get("source_sha256", ""))
        row.setdefault("xg_license", source_manifest.get("license", ""))
        row.setdefault("input_cutoff_utc", row.get("snapshot_retrieved_utc", ""))
        missing = REQUIRED_PRIORS - set(row)
        if missing:
            raise ValueError("prior-feature schema missing: " + ",".join(sorted(missing)))
        cutoff = parse_utc(row["input_cutoff_utc"])
        kickoff = parse_utc(row["kickoff_utc"])
        snapshot = parse_utc(row["xg_snapshot_retrieved_utc"])
        if not cutoff < kickoff or snapshot > cutoff or baseline_at > cutoff:
            held["POINT_IN_TIME_GATE_FAILED"] += 1
            continue
        if row["xg_source_sha256"] != team_source_sha:
            raise ValueError("XG source SHA does not match manifest")
        if snapshot != team_snapshot_at:
            raise ValueError("XG snapshot timestamp does not match manifest")
        fixture_id = row["fixture_id"]
        if fixture_id in seen_fixtures:
            raise ValueError(f"duplicate xG prior fixture id: {fixture_id}")
        seen_fixtures.add(fixture_id)
        if row["xg_license"] != "CC BY 4.0":
            raise ValueError("bootstrap xG row licence mismatch")
        league_baseline = baseline.get("values", {}).get(row["league"])
        if not league_baseline:
            held["MISSING_LEAGUE_BASELINE"] += 1
            continue
        home_age, away_age = int(row["home_xg_age_days"]), int(row["away_xg_age_days"])
        home_last = date.fromisoformat(row["home_latest_xg_match_date"])
        away_last = date.fromisoformat(row["away_latest_xg_match_date"])
        if (home_age < 0 or away_age < 0 or home_age > max_xg_age_days
                or away_age > max_xg_age_days or home_last >= kickoff.date()
                or away_last >= kickoff.date()
                or (kickoff.date() - home_last).days != home_age
                or (kickoff.date() - away_last).days != away_age):
            held["STALE_OR_NON_PRIOR_XG"] += 1
            continue
        if int(row["home_prior_valid_matches"]) < 5 or int(row["away_prior_valid_matches"]) < 5:
            held["INSUFFICIENT_XG_HISTORY"] += 1
            continue

        home_for = as_float(row, "home_prior_xg_for_avg10")
        home_against = as_float(row, "home_prior_xg_against_avg10")
        away_for = as_float(row, "away_prior_xg_for_avg10")
        away_against = as_float(row, "away_prior_xg_against_avg10")
        base_home = float(league_baseline["avg_xg_home"])
        base_away = float(league_baseline["avg_xg_away"])
        if not all(math.isfinite(x) and x > 0 for x in (base_home, base_away)):
            held["INVALID_LEAGUE_BASELINE"] += 1
            continue
        lambda_home = min(4.0, max(0.15, home_for * away_against / base_home))
        lambda_away = min(4.0, max(0.15, away_for * home_against / base_away))
        prediction = summarize(lambda_home, lambda_away)
        forecasts.append({
            "fixture_id": row["fixture_id"], "league": row["league"],
            "source_event_id": row.get("source_event_id", ""),
            "fixture_source_sha256": row.get("fixture_source_sha256", ""),
            "fixture_source_retrieved_at_utc": row.get("fixture_source_retrieved_at_utc", ""),
            "forecast_created_at_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            "home_team_id": row.get("home_team_id", ""),
            "away_team_id": row.get("away_team_id", ""),
            "home_team": row.get("home_team", ""), "away_team": row.get("away_team", ""),
            "kickoff_utc": row["kickoff_utc"], "input_cutoff_utc": row["input_cutoff_utc"],
            "lambda_home": prediction["lambda_home"], "lambda_away": prediction["lambda_away"],
            "p_home": prediction["p_home"], "p_draw": prediction["p_draw"],
            "p_away": prediction["p_away"], "score": prediction["score"],
            "score_probability": prediction["score_probability"],
            "top3": json.dumps(prediction["top3"], ensure_ascii=False, separators=(",", ":")),
            "home_xg_age_days": home_age, "away_xg_age_days": away_age,
            "home_prior_valid_matches": int(row["home_prior_valid_matches"]),
            "away_prior_valid_matches": int(row["away_prior_valid_matches"]),
            "home_latest_xg_match_date": home_last.isoformat(),
            "away_latest_xg_match_date": away_last.isoformat(),
            "xg_source": "xgmind_bootstrap_last10" if status == "ELIGIBLE_BOOTSTRAP_XG" else "xgmind_public_archive_last10",
            "team_snapshot_retrieved_utc": row["xg_snapshot_retrieved_utc"],
            "team_source_sha256": row["xg_source_sha256"],
            "baseline_snapshot_retrieved_utc": baseline["retrieved_at_utc"],
            "baseline_source_sha256": baseline_sha,
            "license": "CC BY 4.0",
            "forecast_status": "DRAFT_XG_ONLY_NOT_LOCKED",
        })
    return forecasts, held



LIVE_REQUIRED_PRIORS = {
    "fixture_id","kickoff_utc","league","xg_source","snapshot_retrieved_utc","source_sha256","eligibility",
    "home_prior_xg_for_avg10","home_prior_xg_against_avg10","away_prior_xg_for_avg10","away_prior_xg_against_avg10",
    "home_prior_valid_matches","away_prior_valid_matches","home_latest_xg_match_date","away_latest_xg_match_date",
    "home_xg_age_days","away_xg_age_days",
}


def score_live_archive_rows(prior_rows, source_manifest, max_xg_age_days=45, min_prior_matches=9):
    """Score the current CC BY 4.0 archive's fixture-keyed priors as xG-only drafts."""
    if (source_manifest.get("schema")!="xgmind-lagged-xg-snapshot-v1"
            or source_manifest.get("source")!="xgmind_public_archive"):
        raise ValueError("unsupported XG Mind live-archive manifest")
    if source_manifest.get("license")!="CC BY 4.0" or source_manifest.get("lag_policy_status")!="EXPECTED_30_DAY_LAG":
        raise ValueError("XG Mind live-archive licence or lag-policy gate failed")
    digest=str(source_manifest.get("source_sha256",""))
    if len(digest)!=64 or any(ch not in "0123456789abcdef" for ch in digest.lower()):
        raise ValueError("XG Mind live-archive source SHA-256 is invalid")
    retrieved=parse_utc(source_manifest["retrieved_at_utc"])
    if len(prior_rows)!=int(source_manifest.get("fixture_count",-1)):
        raise ValueError("XG Mind live-archive fixture row count mismatch")
    eligible_count=sum(r.get("eligibility")=="ELIGIBLE_LAGGED_XG" for r in prior_rows)
    if eligible_count!=int(source_manifest.get("prior_feature_numeric_rows",-1)):
        raise ValueError("XG Mind live-archive eligible row count mismatch")

    forecasts,held= [],Counter()
    seen=set()
    for row in prior_rows:
        if row.get("eligibility")!="ELIGIBLE_LAGGED_XG":
            held[row.get("eligibility","MISSING_STATUS")]+=1
            continue
        missing=LIVE_REQUIRED_PRIORS-set(row)
        if missing:
            raise ValueError("live prior-feature schema missing: "+",".join(sorted(missing)))
        fixture_id=row["fixture_id"]
        if not fixture_id or fixture_id in seen:
            raise ValueError("live XG prior fixture IDs must be unique and nonblank")
        seen.add(fixture_id)
        if row.get("xg_source")!="xgmind_public_archive" or row.get("source_sha256")!=digest:
            raise ValueError("live XG prior source provenance mismatch")
        snapshot=parse_utc(row["snapshot_retrieved_utc"])
        kickoff=parse_utc(row["kickoff_utc"])
        if snapshot!=retrieved or snapshot>=kickoff:
            held["SNAPSHOT_NOT_PRE_KICKOFF"]+=1
            continue
        baseline=source_manifest.get("by_league",{}).get(row["league"])
        if not baseline:
            held["MISSING_LEAGUE_BASELINE"]+=1
            continue
        home_age,away_age=int(row["home_xg_age_days"]),int(row["away_xg_age_days"])
        home_last=date.fromisoformat(row["home_latest_xg_match_date"])
        away_last=date.fromisoformat(row["away_latest_xg_match_date"])
        if (home_age<0 or away_age<0 or home_age>max_xg_age_days or away_age>max_xg_age_days
                or home_last>=kickoff.date() or away_last>=kickoff.date()
                or (kickoff.date()-home_last).days!=home_age
                or (kickoff.date()-away_last).days!=away_age):
            held["STALE_OR_NON_PRIOR_XG"]+=1
            continue
        home_n,away_n=int(row["home_prior_valid_matches"]),int(row["away_prior_valid_matches"])
        if home_n<min_prior_matches or away_n<min_prior_matches:
            held["INSUFFICIENT_XG_HISTORY"]+=1
            continue
        home_for=as_float(row,"home_prior_xg_for_avg10")
        home_against=as_float(row,"home_prior_xg_against_avg10")
        away_for=as_float(row,"away_prior_xg_for_avg10")
        away_against=as_float(row,"away_prior_xg_against_avg10")
        base_home=float(baseline["avg_xg_home"]); base_away=float(baseline["avg_xg_away"])
        if not all(math.isfinite(x) and x>0 for x in (base_home,base_away)):
            held["INVALID_LEAGUE_BASELINE"]+=1
            continue
        lh=min(4.0,max(0.15,home_for*away_against/base_home))
        la=min(4.0,max(0.15,away_for*home_against/base_away))
        prediction=summarize(lh,la)
        forecasts.append({
            "fixture_id":fixture_id,"league":row["league"],
            "source_event_id":row.get("source_event_id",""),
            "fixture_source_sha256":row.get("fixture_source_sha256",""),
            "fixture_source_retrieved_at_utc":row.get("fixture_source_retrieved_at_utc",""),
            "forecast_created_at_utc":datetime.now(timezone.utc).isoformat().replace("+00:00","Z"),
            "home_team_id":row.get("home_team_id",""),"away_team_id":row.get("away_team_id",""),
            "kickoff_utc":row["kickoff_utc"],"input_cutoff_utc":retrieved.isoformat().replace("+00:00","Z"),
            "lambda_home":prediction["lambda_home"],"lambda_away":prediction["lambda_away"],
            "p_home":prediction["p_home"],"p_draw":prediction["p_draw"],"p_away":prediction["p_away"],
            "score":prediction["score"],"score_probability":prediction["score_probability"],
            "top3":json.dumps(prediction["top3"],ensure_ascii=False,separators=(",",":")),
            "home_xg_age_days":home_age,"away_xg_age_days":away_age,
            "home_prior_valid_matches":home_n,"away_prior_valid_matches":away_n,
            "home_latest_xg_match_date":home_last.isoformat(),"away_latest_xg_match_date":away_last.isoformat(),
            "xg_source":"xgmind_public_archive_last10","source_snapshot_retrieved_utc":retrieved.isoformat().replace("+00:00","Z"),
            "source_sha256":digest,"license":"CC BY 4.0","forecast_status":"DRAFT_XG_ONLY_NOT_LOCKED",
        })
    return forecasts,held


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--priors", required=True)
    parser.add_argument("--source-manifest", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--max-xg-age-days", type=int, default=45)
    args = parser.parse_args()
    source_manifest = json.loads(Path(args.source_manifest).read_text(encoding="utf-8"))
    required_columns=(LIVE_REQUIRED_PRIORS if source_manifest.get("schema")=="xgmind-lagged-xg-snapshot-v1"
                      else REQUIRED_PRIORS)
    with open(args.priors, encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames or not required_columns.issubset(set(reader.fieldnames)):
            raise ValueError("XG Mind prior-feature CSV schema is incomplete")
        prior_rows = list(reader)
    if source_manifest.get("schema")=="xgmind-lagged-xg-snapshot-v1":
        forecasts,held=score_live_archive_rows(prior_rows,source_manifest,args.max_xg_age_days)
        source_name="XG Mind public CC BY 4.0 lagged archive"
        source_kind="xgmind_public_archive_last10"
    else:
        forecasts,held=score_rows(prior_rows,source_manifest,args.max_xg_age_days)
        source_name="XG Mind CC BY 4.0 bootstrap"
        source_kind="xgmind_bootstrap_last10"
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    fields = list(forecasts[0]) if forecasts else [
        "fixture_id", "league", "kickoff_utc", "input_cutoff_utc",
        "xg_source", "forecast_status"
    ]
    with (out / "xg_forecasts.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(forecasts)
    summary = {
        "schema": "xgmind-xg-only-forecast-report-v1",
        "forecast_count": len(forecasts), "held_count": sum(held.values()),
        "held_reasons": dict(held), "max_xg_age_days": args.max_xg_age_days,
        "forecast_status": "DRAFT_XG_ONLY_NOT_LOCKED",
        "source": source_name,"xg_source":source_kind,
        "model_ingestion_enabled": False,
    }
    (out / "xg_forecast_manifest.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
