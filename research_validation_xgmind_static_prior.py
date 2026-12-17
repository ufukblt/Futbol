#!/usr/bin/env python3
"""Evaluate XGMind as a static 2025/26 pre-season xG prior on 2026/27 targets.

Form uses all strictly earlier results. XG uses only the completed 2025/26
XGMind cohort for every 2026/27 target; current-season xG is never read.
This is retrospective research, not prospective lock evidence or promotion.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from datetime import date, datetime, timezone
from pathlib import Path

from offline_model_engine import (
    load_matches, predict, summarize, outcome, brier, normalize_name, MIN_HISTORY,
)
from research_validation import (
    chronological_windows, metric_block, bootstrap_delta,
    reliability, outcome_reliability, outcome_reliability_by_league,
    summarize_details, validate_unique_matches,
)

LEAGUES = ["Premier League", "La Liga", "Bundesliga", "Serie A", "Ligue 1"]
DEFAULT_EVALUATION_FROM = date(2026, 7, 1)
OUT = Path("research_outputs")


def evaluate_static_prior(rows, evaluation_from=DEFAULT_EVALUATION_FROM):
    targets = [r for r in rows if r["date"] >= evaluation_from]
    if not targets:
        raise ValueError("No current-season evaluation targets found")
    prior_by_league = {
        league: [r for r in rows if r["league"] == league and r["date"] < evaluation_from]
        for league in LEAGUES
    }
    details = {"form": [], "xg": [], "harman50": []}
    for target in targets:
        hist = [r for r in rows if r["date"] < target["date"]]
        home = target.get("home_key", normalize_name(target["home"]))
        away = target.get("away_key", normalize_name(target["away"]))
        form = predict(hist, target["league"], home, away, "form")
        xg = predict(prior_by_league.get(target["league"], []),
                     target["league"], home, away, "xg")
        predictions = {"form": form, "xg": xg}
        if form is not None and xg is not None:
            predictions["harman50"] = summarize(
                (form["lambda_home"] + xg["lambda_home"]) / 2,
                (form["lambda_away"] + xg["lambda_away"]) / 2,
            )
        actual = outcome(target["hg"], target["ag"])
        actual_score = f'{int(target["hg"])}-{int(target["ag"])}'
        for model, prediction in predictions.items():
            if prediction is None:
                continue
            probs = [prediction["p_home"], prediction["p_draw"], prediction["p_away"]]
            predicted_score = prediction["score"]
            sh, sa = map(int, predicted_score.split("-"))
            details[model].append({
                "date": target["date"].isoformat(),
                "league": target["league"],
                "home": target["home"],
                "away": target["away"],
                "actual_score": actual_score,
                "log_loss": -__import__("math").log(max(probs[actual], 1e-12)),
                "brier": brier(probs, actual),
                "correct_1x2": max(range(3), key=probs.__getitem__) == actual,
                "p_home": probs[0], "p_draw": probs[1], "p_away": probs[2],
                "actual_outcome": actual,
                "exact": predicted_score == actual_score,
                "top3_hit": actual_score in {x["score"] for x in prediction["top3"]},
                "top1_score_probability": prediction["score_probability"],
                "within1": abs(sh - target["hg"]) <= 1 and abs(sa - target["ag"]) <= 1,
                "xg_prior_cutoff": evaluation_from.isoformat() if model in ("xg", "harman50") else None,
            })
    return details


def build_xg_prior_coverage(rows, evaluation_from):
    targets = [r for r in rows if r["date"] >= evaluation_from]
    target_teams = {league: set() for league in LEAGUES}
    for row in targets:
        if row["league"] in target_teams:
            target_teams[row["league"]].update((
                row.get("home_key", normalize_name(row["home"])),
                row.get("away_key", normalize_name(row["away"])),
            ))
    coverage = {}
    for league in LEAGUES:
        prior = [r for r in rows if r["league"] == league and r["date"] < evaluation_from]
        counts = Counter()
        complete = [r for r in prior if r.get("hxg") is not None and r.get("axg") is not None]
        for row in complete:
            counts[row.get("home_key", normalize_name(row["home"]))] += 1
            counts[row.get("away_key", normalize_name(row["away"]))] += 1
        covered = sorted(team for team in target_teams[league] if counts[team] >= MIN_HISTORY)
        missing = sorted(team for team in target_teams[league] if counts[team] < MIN_HISTORY)
        coverage[league] = {
            "prior_matches": len(prior),
            "prior_matches_with_both_xg": len(complete),
            "target_teams": len(target_teams[league]),
            "target_teams_with_min_history": len(covered),
            "target_teams_below_min_history": missing,
            "minimum_team_history": MIN_HISTORY,
        }
    return coverage


def build_report(workbook: Path, minimum: int, evaluation_from: date, evaluation_to: date | None):
    rows = load_matches(workbook)
    target_rows = [r for r in rows if r["date"] >= evaluation_from and
                   (evaluation_to is None or r["date"] <= evaluation_to)]
    if not target_rows:
        raise ValueError("Evaluation date range contains no targets")
    # Evaluate only the requested target period; retain earlier history as training.
    if evaluation_to is not None:
        rows = [r for r in rows if r["date"] <= evaluation_to]
    xg_prior_coverage = build_xg_prior_coverage(rows, evaluation_from)
    details = evaluate_static_prior(rows, evaluation_from)
    if evaluation_to is not None:
        details = {model: [r for r in values
                           if date.fromisoformat(r["date"]) <= evaluation_to]
                   for model, values in details.items()}
    validate_unique_matches([
        {"date": r["date"], "league": r["league"], "home": r["home"], "away": r["away"]}
        for r in details["form"]
    ])
    chunks, partition_feasible, partition = chronological_windows(details, LEAGUES, minimum)
    windows = []
    for i, league_keys in enumerate(chunks, 1):
        key_sets = {league: set(keys) for league, keys in league_keys.items()}
        by_model = {
            model: [r for r in values if (r["date"], r["league"], r["home"], r["away"])
                    in key_sets.get(r["league"], set())]
            for model, values in details.items()
        }
        by_league = {
            league: {model: metric_block([r for r in values if r["league"] == league])
                     for model, values in by_model.items()}
            for league in LEAGUES
        }
        model_minimums = {
            model: all(by_league[league][model]["matches"] >= minimum for league in LEAGUES)
            for model in by_model
        }
        all_dates = [key[0] for keys in league_keys.values() for key in keys]
        windows.append({
            "window": i,
            "start": min(all_dates) if all_dates else None,
            "end": max(all_dates) if all_dates else None,
            "league_ranges": {
                league: [keys[0][0], keys[-1][0]] if keys else None
                for league, keys in league_keys.items()
            },
            "models": {model: metric_block(values) for model, values in by_model.items()},
            "by_league": by_league,
            "model_window_minimums_met": model_minimums,
            "all_models_minimums_met": all(model_minimums.values()),
            "league_window_minimums_met": model_minimums.get("form", False),
        })
    comparisons = {}
    for challenger in ("xg", "harman50"):
        for key in ("log_loss", "brier", "exact", "top3_hit"):
            comparisons[f"{challenger}_minus_form_{key}"] = bootstrap_delta(
                details[challenger], details["form"], key=key
            )
    release = {
        "historical_window_coverage": partition_feasible and all(w["all_models_minimums_met"] for w in windows),
        "form_window_coverage": partition_feasible and all(w["model_window_minimums_met"].get("form", False) for w in windows),
        "xg_window_coverage": partition_feasible and all(w["model_window_minimums_met"].get("xg", False) for w in windows),
        "harman50_window_coverage": partition_feasible and all(w["model_window_minimums_met"].get("harman50", False) for w in windows),
        "prospective_locks": None,
        "prospective_lock_status": "NOT_QUERIED_BY_THIS_OFFLINE_SCRIPT",
        "minimum_prospective_locks_required": 100,
        "decision": "HOLD",
        "reason": "Static prior research is retrospective only. Every model must independently meet the three-window minimum and prospective immutable locks must be independently verified.",
    }
    report = {
        "schema": "xgmind-static-prior-three-window-validation-v1",
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "source_workbook": workbook.name,
        "scope": "XGMind 2025/26 static pre-season xG prior on 2026/27 targets; Form uses strictly earlier scores; current-season xG is never used.",
        "evaluation_period": {"from": evaluation_from.isoformat(),
                              "to": evaluation_to.isoformat() if evaluation_to else None,
                              "prior_xg_cutoff": evaluation_from.isoformat()},
        "method": {
            "xg_prior_source": "XGMind CC BY 4.0 2025/26 only",
            "xg_prior_static_for_all_targets": True,
            "current_season_xg_used": False,
            "form_history": "All strictly earlier completed matches; same-day targets excluded.",
            "xg_history": "Only completed rows strictly before 2026-07-01; never rolls forward with 2026/27 results.",
            "windows": 3,
            "minimum_league_window_matches": minimum,
            "same_day_clusters_indivisible": True,
            "partition": partition,
        },
        "xg_prior_coverage_by_league": xg_prior_coverage,
        "xg_prior_coverage_by_league": xg_prior_coverage,
        "overall": summarize_details(details),
        "windows": windows,
        "paired_comparisons": comparisons,
        "top1_score_probability_reliability": {m: reliability(a) for m, a in details.items()},
        "one_vs_rest_1x2_reliability": {m: outcome_reliability(a) for m, a in details.items()},
        "one_vs_rest_1x2_reliability_by_league": outcome_reliability_by_league(details),
        "release_gate": release,
    }
    return report


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--workbook", required=True)
    parser.add_argument("--min-league-window", type=int, default=20)
    parser.add_argument("--evaluation-from", default=DEFAULT_EVALUATION_FROM.isoformat())
    parser.add_argument("--evaluation-to", default="2027-06-30")
    parser.add_argument("--out", default=str(OUT / "xgmind_static_prior_three_window_validation.json"))
    args = parser.parse_args()
    start = date.fromisoformat(args.evaluation_from)
    end = date.fromisoformat(args.evaluation_to) if args.evaluation_to else None
    report = build_report(Path(args.workbook), args.min_league_window, start, end)
    output = Path(args.out)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({
        "overall": report["overall"],
        "windows": [{
            "window": w["window"],
            "league_xg_counts": {league: w["by_league"][league]["xg"]["matches"] for league in LEAGUES},
            "league_harman_counts": {league: w["by_league"][league]["harman50"]["matches"] for league in LEAGUES},
            "model_window_minimums_met": w["model_window_minimums_met"],
        } for w in report["windows"]],
        "release_gate": report["release_gate"],
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
