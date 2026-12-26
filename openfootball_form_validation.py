#!/usr/bin/env python3
"""Independent OpenFootball CC0 multi-season Form-only validation.

Uses 2024/25 as prior history and 2025/26 as chronological evaluation targets.
No xG, lineups, odds, ESPN, Open-Matchday, PitchAPI or StrikerAPI fields are used.
Raw provider payloads are fetched into memory only; the report retains hashes and metrics.
"""
from __future__ import annotations
import hashlib, json, math, random, urllib.request
from collections import Counter, defaultdict
from datetime import date, datetime, timezone
from pathlib import Path

from offline_model_engine import normalize_name, predict, outcome, brier
from research_validation import chronological_windows, match_key

LEAGUES = {
    "Premier League": "en.1.json",
    "La Liga": "es.1.json",
    "Bundesliga": "de.1.json",
    "Serie A": "it.1.json",
    "Ligue 1": "fr.1.json",
}
BASE = "https://raw.githubusercontent.com/openfootball/football.json/master"
PRIOR_SEASON = "2024-25"
EVALUATION_SEASON = "2025-26"
MIN_TARGET_ROWS = {"Premier League": 350, "La Liga": 350, "Bundesliga": 280, "Serie A": 350, "Ligue 1": 280}
MIN_WINDOW = 20
BOOTSTRAPS = 4000
SEED = 20261226


def fetch_json(url: str) -> tuple[dict, str]:
    request = urllib.request.Request(url, headers={"User-Agent": "ufukblt-football-research/1.0"})
    with urllib.request.urlopen(request, timeout=45) as response:
        raw = response.read()
    payload = json.loads(raw.decode("utf-8"))
    if not isinstance(payload, dict) or not isinstance(payload.get("matches"), list):
        raise ValueError(f"Invalid OpenFootball JSON structure: {url}")
    return payload, hashlib.sha256(raw).hexdigest()


def full_time_score(match: dict):
    score = match.get("score")
    if isinstance(score, dict):
        pair = score.get("ft")
    elif isinstance(score, list):
        pair = score
    else:
        pair = None
    if not isinstance(pair, list) or len(pair) != 2:
        return None
    home, away = pair
    if any(isinstance(x, bool) or not isinstance(x, (int, float)) or not float(x).is_integer() or x < 0 for x in pair):
        return None
    return int(home), int(away)


def load_aliases(workbook: str | None) -> dict:
    if not workbook:
        return {}
    from openpyxl import load_workbook
    wb = load_workbook(workbook, read_only=True, data_only=True)
    try:
        if "Takim_Adi_Denetimi" not in wb.sheetnames:
            return {}
        rows = wb["Takim_Adi_Denetimi"].iter_rows(values_only=True)
        header = next(rows, None)
        if not header:
            return {}
        idx = {str(v).strip(): i for i, v in enumerate(header) if v is not None}
        required = ("Lig", "Kaynak takım adı", "Standart eşleşme anahtarı")
        if any(k not in idx for k in required):
            return {}
        out = {}
        for row in rows:
            if not row:
                continue
            league, source, key = (row[idx[k]] for k in required)
            if league is not None and source is not None and key is not None:
                out[(str(league), str(source))] = str(key)
        return out
    finally:
        wb.close()


def season_rows(season: str, league: str, file_name: str, aliases: dict):
    url = f"{BASE}/{season}/{file_name}"
    payload, digest = fetch_json(url)
    rows = []
    rejected = 0
    for match in payload["matches"]:
        pair = full_time_score(match)
        if pair is None:
            rejected += 1
            continue
        day = date.fromisoformat(str(match.get("date", ""))[:10])
        home = str(match.get("team1") or "").strip()
        away = str(match.get("team2") or "").strip()
        if not home or not away or home == away:
            rejected += 1
            continue
        rows.append({
            "league": league, "date": day, "home": home, "away": away,
            "home_key": aliases.get((league, home), normalize_name(home)),
            "away_key": aliases.get((league, away), normalize_name(away)),
            "hg": pair[0], "ag": pair[1],
            "source": "openfootball_cc0", "season": season,
        })
    return rows, {
        "url": url, "sha256": digest, "total_fixtures": len(payload["matches"]),
        "completed_results": len(rows), "unscored_or_invalid": rejected,
        "dataset_name": payload.get("name"),
    }


def metric_block(rows: list[dict]) -> dict:
    n = len(rows)
    if not n:
        return {"matches": 0}
    return {
        "matches": n,
        "log_loss": round(sum(r["log_loss"] for r in rows) / n, 6),
        "brier": round(sum(r["brier"] for r in rows) / n, 6),
        "accuracy_1x2_pct": round(100 * sum(r["correct_1x2"] for r in rows) / n, 2),
        "exact_score_pct": round(100 * sum(r["exact"] for r in rows) / n, 2),
        "top3_exact_score_pct": round(100 * sum(r["top3_hit"] for r in rows) / n, 2),
        "within1_score_pct": round(100 * sum(r["within1"] for r in rows) / n, 2),
    }


def cluster_bootstrap(rows: list[dict], field: str, iterations: int = BOOTSTRAPS):
    grouped = defaultdict(list)
    for row in rows:
        grouped[row["date"]].append(float(row[field]))
    clusters = [values for _, values in sorted(grouped.items())]
    if len(clusters) < 2:
        return {"date_clusters": len(clusters), "mean": None, "ci95_low": None, "ci95_high": None}
    rng = random.Random(SEED + len(rows) + len(clusters))
    draws = []
    for _ in range(iterations):
        sample = [rng.choice(clusters) for _ in clusters]
        flat = [value for cluster in sample for value in cluster]
        draws.append(sum(flat) / len(flat))
    draws.sort()
    return {
        "date_clusters": len(clusters),
        "mean": round(sum(v for group in clusters for v in group) / sum(len(g) for g in clusters), 6),
        "ci95_low": round(draws[int(0.025 * iterations)], 6),
        "ci95_high": round(draws[min(iterations - 1, int(0.975 * iterations))], 6),
        "bootstrap_iterations": iterations,
        "resampling_unit": "whole_match_date_cluster",
    }


def evaluate_form(prior_rows: list[dict], target_rows: list[dict]) -> list[dict]:
    history = sorted(prior_rows + target_rows, key=lambda r: (r["date"], r["league"], r["home"], r["away"]))
    targets = [r for r in history if r["season"] == EVALUATION_SEASON]
    details = []
    for target in targets:
        hist = [r for r in history if r["league"] == target["league"] and r["date"] < target["date"]]
        pred = predict(hist, target["league"], target["home_key"], target["away_key"], "form")
        if not pred:
            continue
        actual = outcome(target["hg"], target["ag"])
        probs = [pred["p_home"], pred["p_draw"], pred["p_away"]]
        actual_score = f'{target["hg"]}-{target["ag"]}'
        ph, pa = map(int, pred["score"].split("-"))
        details.append({
            "date": target["date"].isoformat(), "league": target["league"],
            "home": target["home"], "away": target["away"],
            "actual_score": actual_score,
            "log_loss": -math.log(max(probs[actual], 1e-12)),
            "brier": brier(probs, actual),
            "correct_1x2": max(range(3), key=probs.__getitem__) == actual,
            "exact": pred["score"] == actual_score,
            "top3_hit": actual_score in {x["score"] for x in pred["top3"]},
            "within1": abs(ph - target["hg"]) <= 1 and abs(pa - target["ag"]) <= 1,
        })
    return details


def run(workbook: str | None = None) -> dict:
    aliases = load_aliases(workbook)
    prior, targets, source_manifest = [], [], {}
    for league, filename in LEAGUES.items():
        prior_rows, prior_meta = season_rows(PRIOR_SEASON, league, filename, aliases)
        target_rows, target_meta = season_rows(EVALUATION_SEASON, league, filename, aliases)
        if len(target_rows) < MIN_TARGET_ROWS[league]:
            raise ValueError(f"Insufficient OpenFootball {EVALUATION_SEASON} results for {league}: {len(target_rows)}")
        prior.extend(prior_rows)
        targets.extend(target_rows)
        source_manifest[league] = {"prior": prior_meta, "evaluation": target_meta}
    details = evaluate_form(prior, targets)
    league_counts = Counter(row["league"] for row in details)
    missing = {lg: league_counts.get(lg, 0) for lg in LEAGUES if league_counts.get(lg, 0) < 3 * MIN_WINDOW}
    windows, feasible, partition = chronological_windows({"form": details}, list(LEAGUES), MIN_WINDOW)
    window_reports = []
    for i, group in enumerate(windows, 1):
        by_league = {lg: [r for r in details if match_key(r) in set(group.get(lg, []))] for lg in LEAGUES}
        counts = {lg: len(by_league[lg]) for lg in LEAGUES}
        window_reports.append({
            "window": i,
            "start": min((r["date"] for arr in by_league.values() for r in arr), default=None),
            "end": max((r["date"] for arr in by_league.values() for r in arr), default=None),
            "league_counts": counts,
            "minimums_met": all(v >= MIN_WINDOW for v in counts.values()),
            "metrics": {lg: metric_block(by_league[lg]) for lg in LEAGUES},
        })
    report = {
        "schema": "openfootball-cc0-multiseason-form-validation-v1",
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "model": "Form-only; last-five goals scored/conceded; no xG or other provider inputs",
        "training_history_season": PRIOR_SEASON,
        "evaluation_target_season": EVALUATION_SEASON,
        "evaluation_matches": len(details),
        "evaluation_matches_by_league": dict(league_counts),
        "prior_history_rows_by_league": dict(Counter(r["league"] for r in prior)),
        "source_manifest": source_manifest,
        "overall_metrics": metric_block(details),
        "bootstrap_ci": {
            "log_loss": cluster_bootstrap(details, "log_loss"),
            "brier": cluster_bootstrap(details, "brier"),
        },
        "windows": window_reports,
        "partition": partition,
        "release_gate": {
            "three_windows_each_league_min_20": feasible and all(w["minimums_met"] for w in window_reports),
            "form_only_scope": True,
            "xg_harman50_validated": False,
            "prospective_locks_substitute": False,
            "decision": "PASS_FORM_HISTORY_ONLY" if feasible and all(w["minimums_met"] for w in window_reports) else "HOLD",
        },
    }
    return report


def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--workbook", default=None, help="Private workbook used only for exact team-name alias crosswalk")
    parser.add_argument("--out", default="research_outputs/openfootball_form_validation.json")
    args = parser.parse_args()
    report = run(args.workbook)
    target = Path(args.out)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "evaluation_matches": report["evaluation_matches"],
        "evaluation_matches_by_league": report["evaluation_matches_by_league"],
        "windows": [{"window": w["window"], "league_counts": w["league_counts"], "minimums_met": w["minimums_met"]} for w in report["windows"]],
        "decision": report["release_gate"]["decision"],
    }, ensure_ascii=False))
    if report["release_gate"]["decision"] != "PASS_FORM_HISTORY_ONLY":
        raise SystemExit("OpenFootball multi-season Form validation did not meet all three-window minimums.")


if __name__ == "__main__":
    main()
