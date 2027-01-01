#!/usr/bin/env python3
"""Reconstruct The Open Model club score grid from date-locked Elo snapshots.

This is an isolated external benchmark. It never reads or writes the user's
internal match archive, Supabase, production model inputs, or prediction locks.
Only exact normalized team-name matches are accepted; unknown aliases remain
unmatched rather than being guessed.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import re
import urllib.request
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

from the_open_model_score_engine import score_grid

CSV_URL = "https://theopenmodel.com/data/predictions.csv"
SNAPSHOT_URL = "https://raw.githubusercontent.com/Hicruben/theopenmodel/main/data/snapshots/{date}.json"
LEAGUES = {"premier-league", "la-liga", "bundesliga", "serie-a", "ligue-1"}


def fetch(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "Futbol-OpenModel-Elo-Audit/1.0"})
    with urllib.request.urlopen(req, timeout=45) as response:
        return response.read()


def parse_dt(value: str) -> datetime:
    dt = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    if dt.tzinfo is None:
        raise ValueError("timestamp lacks timezone")
    return dt.astimezone(timezone.utc)


def normalize_team(value: str) -> str:
    return re.sub(r"[^a-z0-9]", "", value.casefold())


def build_elo_map(snapshot: dict, league: str) -> dict[str, float]:
    teams = snapshot.get("leagues", {}).get(league)
    if not isinstance(teams, list):
        raise ValueError(f"league roster missing: {league}")
    result = {}
    for team in teams:
        name, rating = team.get("club"), team.get("elo")
        if not isinstance(name, str) or not isinstance(rating, (int, float)):
            continue
        key = normalize_team(name)
        if key in result:
            raise ValueError(f"duplicate normalized team name: {name}")
        result[key] = float(rating)
    return result


def evaluate_match(row: dict, elo: dict[str, float]) -> dict:
    home_key, away_key = normalize_team(row["home"]), normalize_team(row["away"])
    if home_key not in elo or away_key not in elo:
        missing = [name for name, key in ((row["home"], home_key), (row["away"], away_key)) if key not in elo]
        raise ValueError("team Elo not found (exact-name policy): " + ", ".join(missing))
    grid = score_grid(elo[home_key], elo[away_key])
    hg, ag = int(row["homeGoals"]), int(row["awayGoals"])
    exact_available = hg < 5 and ag < 5
    ranked_all = sorted(
        ((grid["grid_0_to_5plus"][h][a], h, a) for h in range(6) for a in range(6)),
        reverse=True,
    )
    best_p, best_h, best_a = ranked_all[0]
    ranked = [(h, a) for _, h, a in ranked_all]
    actual_probability = grid["grid_0_to_5plus"][hg][ag] if exact_available else None
    predicted_exact = best_h < 5 and best_a < 5
    within_one_goal = (
        abs(best_h - hg) <= 1 and abs(best_a - ag) <= 1
        if exact_available and predicted_exact else None
    )
    return {
        "exact_available": exact_available,
        "actual_score_probability": actual_probability,
        "top1_exact": exact_available and (hg, ag) in ranked[:1],
        "top3_exact": exact_available and (hg, ag) in ranked[:3],
        "top5_exact": exact_available and (hg, ag) in ranked[:5],
        "within_one_goal": within_one_goal,
        "goal_abs_error_home": abs(grid["lambda_home"] - hg),
        "goal_abs_error_away": abs(grid["lambda_away"] - ag),
        "scoreline_nll": -math.log(max(actual_probability, 1e-15)) if exact_available else None,
        "predicted_home_goals": grid["lambda_home"],
        "predicted_away_goals": grid["lambda_away"],
    }


def aggregate(items: list[dict]) -> dict:
    n = len(items)
    if not n:
        return {"n": 0}
    exact = [x for x in items if x["exact_available"]]
    within = [x["within_one_goal"] for x in items if x["within_one_goal"] is not None]
    return {
        "n": n,
        "exact_score_n": len(exact),
        "within_one_goal_n": len(within),
        "top1_exact_accuracy": sum(x["top1_exact"] for x in exact) / len(exact) if exact else None,
        "top3_exact_accuracy": sum(x["top3_exact"] for x in exact) / len(exact) if exact else None,
        "top5_exact_accuracy": sum(x["top5_exact"] for x in exact) / len(exact) if exact else None,
        "within_one_goal_accuracy": sum(within) / len(within) if within else None,
        "goal_mae_home": sum(x["goal_abs_error_home"] for x in items) / n,
        "goal_mae_away": sum(x["goal_abs_error_away"] for x in items) / n,
        "scoreline_log_loss": sum(x["scoreline_nll"] for x in exact) / len(exact) if exact else None,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out-dir", default="artifacts/the_open_model_elo")
    args = parser.parse_args()

    rows = list(csv.DictReader(fetch(CSV_URL).decode("utf-8-sig").splitlines()))
    dates = sorted({r.get("lockedOn", "").strip()[:10] for r in rows if r.get("lockedOn", "").strip()})
    snapshots, snapshot_errors = {}, {}
    for day in dates:
        try:
            data = json.loads(fetch(SNAPSHOT_URL.format(date=day)).decode("utf-8"))
            if data.get("date") != day:
                raise ValueError("snapshot date field mismatch")
            snapshots[day] = data
        except Exception as exc:
            snapshot_errors[day] = str(exc)

    evaluated, rejected, coverage = [], [], defaultdict(lambda: {"rows": 0, "matched": 0, "unmatched": 0})
    for line, row in enumerate(rows, start=2):
        try:
            if not row.get("result", "").strip():
                continue
            league = row["league"].strip().lower()
            if league not in LEAGUES:
                raise ValueError("unknown league")
            kickoff = parse_dt(row["kickoff"])
            day = row["lockedOn"].strip()[:10]
            snapshot = snapshots.get(day)
            if snapshot is None:
                raise ValueError("snapshot unavailable: " + snapshot_errors.get(day, "missing"))
            generated = parse_dt(snapshot["generatedAt"])
            if generated >= kickoff:
                raise ValueError("snapshot generatedAt is not strictly pre-kickoff")
            elo = build_elo_map(snapshot, league)
            coverage[league]["rows"] += 1
            result = evaluate_match(row, elo)
            coverage[league]["matched"] += 1
            result.update({"league": league, "lockedOn": day, "kickoff": row["kickoff"],
                           "home": row["home"], "away": row["away"],
                           "homeGoals": int(row["homeGoals"]), "awayGoals": int(row["awayGoals"]),
                           "snapshot_generated_at_utc": generated.isoformat()})
            evaluated.append(result)
        except Exception as exc:
            if row.get("result", "").strip():
                league = row.get("league", "UNKNOWN").strip().lower()
                coverage[league]["unmatched"] += 1
                rejected.append({"csv_line": line, "home": row.get("home"), "away": row.get("away"), "reason": str(exc)})

    by_league = defaultdict(list)
    for item in evaluated:
        by_league[item["league"]].append(item)
    report = {
        "source": "The Open Model",
        "method": "Date-locked ClubElo -> expected goals -> Dixon-Coles score grid",
        "snapshot_dates_in_ledger": len(dates),
        "snapshot_dates_loaded": len(snapshots),
        "snapshot_errors": snapshot_errors,
        "evaluated_matches": len(evaluated),
        "rejected_or_unmatched_settled_matches": len(rejected),
        "team_matching": "exact normalized names only; no fuzzy matching or inferred aliases",
        "overall": aggregate(evaluated),
        "per_league": {league: aggregate(by_league[league]) for league in sorted(LEAGUES)},
        "team_coverage": dict(coverage),
        "rejected": rejected,
        "limitations": [
            "The score grid groups 5+ goals into a bucket; exact-score metrics exclude matches where either final score is 5 or more.",
            "This reproduces the published Elo-to-Dixon-Coles method; it does not establish that the source's full private pipeline is identical.",
            "Only rows with a settled final score and a valid pre-kickoff dated snapshot are evaluated.",
        ],
        "scope": "EXTERNAL_BENCHMARK_ONLY; NOT_A_PRODUCTION_MODEL; NOT_MERGED_WITH_INTERNAL_TRACKS",
    }
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    path = out / "elo_score_backtest.json"
    path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: report[k] for k in ("snapshot_dates_in_ledger", "snapshot_dates_loaded",
          "snapshot_errors", "evaluated_matches", "rejected_or_unmatched_settled_matches",
          "overall", "per_league", "team_coverage", "scope")}, indent=2, ensure_ascii=False))
    print(f"ELO_BACKTEST_REPORT={path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
