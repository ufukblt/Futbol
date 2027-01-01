#!/usr/bin/env python3
"""Fetch and audit The Open Model's public prediction ledger.

Isolated external benchmark only. No writes to Supabase, model inputs,
canonical archives, or prediction-lock tables.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import os
import urllib.error
import urllib.request
from collections import defaultdict
from datetime import date, datetime, timezone
from pathlib import Path

URL = "https://theopenmodel.com/data/predictions.csv"
GITHUB_API = "https://api.github.com/repos/Hicruben/theopenmodel/commits"
REQUIRED = {
    "kickoff", "league", "home", "away", "pHome", "pDraw", "pAway",
    "modelPick", "lockedOn", "homeGoals", "awayGoals", "result", "correct",
}
OUTCOMES = ("home", "draw", "away")
LEAGUES = {"premier-league", "la-liga", "bundesliga", "serie-a", "ligue-1"}


def parse_kickoff(value: str) -> datetime:
    dt = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    if dt.tzinfo is None:
        raise ValueError("kickoff timestamp lacks timezone")
    return dt.astimezone(timezone.utc)


def github_snapshot_commit(lock_date: str, token: str | None) -> dict:
    url = f"{GITHUB_API}?path=data/snapshots/{lock_date}.json&per_page=1"
    headers = {
        "User-Agent": "Futbol-OpenModel-Benchmark/1.0",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as response:
        payload = json.loads(response.read().decode("utf-8"))
    if not isinstance(payload, list) or not payload:
        raise ValueError("snapshot commit not found")
    commit = payload[0]
    committer = commit.get("commit", {}).get("committer", {}).get("date")
    if not committer:
        raise ValueError("snapshot commit has no committer timestamp")
    committed_at = datetime.fromisoformat(committer.replace("Z", "+00:00")).astimezone(timezone.utc)
    return {
        "sha": commit.get("sha"),
        "committed_at_utc": committed_at.isoformat(),
        "commit_date_utc": committed_at.date().isoformat(),
    }


def validate_lock(locked_value: str, kickoff: datetime, commit_info: dict) -> str:
    value = locked_value.strip()
    lock_date = date.fromisoformat(value[:10])
    if lock_date.isoformat() != value[:10]:
        raise ValueError("invalid lockedOn date")
    committed_at = datetime.fromisoformat(commit_info["committed_at_utc"])
    if committed_at >= kickoff:
        raise ValueError("snapshot commit timestamp is not strictly pre-kickoff")
    if committed_at.date() != lock_date:
        raise ValueError("snapshot commit UTC date disagrees with lockedOn date")
    return committed_at.isoformat()


def wilson_interval(successes: int, n: int, z: float = 1.959963984540054):
    if n == 0:
        return None
    p = successes / n
    den = 1.0 + z * z / n
    centre = (p + z * z / (2.0 * n)) / den
    half = z * math.sqrt((p * (1.0 - p) / n) + (z * z / (4.0 * n * n))) / den
    return [max(0.0, centre - half), min(1.0, centre + half)]


def score_metrics(rows):
    n = len(rows)
    if not n:
        return {"n": 0, "accuracy": None, "accuracy_wilson_95": None, "brier": None, "log_loss": None}
    correct = 0
    brier_sum = 0.0
    log_sum = 0.0
    for row in rows:
        actual = row["result"].strip().lower()
        pick = row["modelPick"].strip().lower()
        correct += pick == actual
        probs = row["_probabilities"]
        brier_sum += sum((probs[j] - (1.0 if OUTCOMES[j] == actual else 0.0)) ** 2 for j in range(3))
        log_sum += -math.log(max(probs[OUTCOMES.index(actual)], 1e-15))
    return {
        "n": n,
        "accuracy": correct / n,
        "accuracy_wilson_95": wilson_interval(correct, n),
        "brier": brier_sum / n,
        "log_loss": log_sum / n,
    }


def validate_settlement(row):
    result = row["result"].strip().lower()
    hg_raw, ag_raw = row["homeGoals"].strip(), row["awayGoals"].strip()
    correct_raw = row["correct"].strip().lower()
    if not result:
        if hg_raw or ag_raw or correct_raw:
            raise ValueError("unsettled row has partial settlement fields")
        return False
    if result not in OUTCOMES:
        raise ValueError("invalid result label")
    if not hg_raw or not ag_raw:
        raise ValueError("settled result lacks final score")
    hg, ag = int(hg_raw), int(ag_raw)
    if hg < 0 or ag < 0:
        raise ValueError("negative final score")
    derived = "home" if hg > ag else "away" if hg < ag else "draw"
    if derived != result:
        raise ValueError("result label disagrees with final score")
    if correct_raw not in {"true", "false"}:
        raise ValueError("settled row has invalid correct flag")
    derived_correct = row["modelPick"].strip().lower() == result
    if (correct_raw == "true") != derived_correct:
        raise ValueError("correct flag disagrees with modelPick and result")
    return True


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default="artifacts/the_open_model")
    ap.add_argument("--url", default=URL)
    args = ap.parse_args()

    req = urllib.request.Request(args.url, headers={"User-Agent": "Futbol-OpenModel-Benchmark/1.0"})
    with urllib.request.urlopen(req, timeout=45) as response:
        raw = response.read()
        source_status = response.status

    digest = hashlib.sha256(raw).hexdigest()
    rows = list(csv.DictReader(raw.decode("utf-8-sig").splitlines()))
    headers = set(rows[0].keys()) if rows else set()
    missing = sorted(REQUIRED - headers)
    if missing:
        raise SystemExit(f"SCHEMA_UNVERIFIED: missing columns: {missing}")

    token = os.environ.get("GITHUB_TOKEN")
    lock_dates = sorted({row["lockedOn"].strip()[:10] for row in rows if row.get("lockedOn", "").strip()})
    snapshot_commits = {}
    snapshot_commit_errors = {}
    for lock_date in lock_dates:
        try:
            snapshot_commits[lock_date] = github_snapshot_commit(lock_date, token)
        except Exception as exc:
            snapshot_commit_errors[lock_date] = str(exc)

    checked, settled, rejected, seen = [], [], [], set()
    for i, row in enumerate(rows, start=2):
        try:
            kickoff = parse_kickoff(row["kickoff"])
            lock_date = row["lockedOn"].strip()[:10]
            commit_info = snapshot_commits.get(lock_date)
            if not commit_info:
                raise ValueError(f"snapshot commit evidence unavailable: {snapshot_commit_errors.get(lock_date, 'missing')}")
            lock_evidence = validate_lock(row["lockedOn"], kickoff, commit_info)
            probs = [float(row["pHome"]), float(row["pDraw"]), float(row["pAway"])]
            if any(not math.isfinite(p) or p < 0 or p > 1 for p in probs):
                raise ValueError("invalid probability")
            if abs(sum(probs) - 1.0) > 0.015:
                raise ValueError("probabilities do not sum to 1")
            if row["modelPick"].strip().lower() not in OUTCOMES:
                raise ValueError("invalid modelPick")
            league = row["league"].strip().lower()
            if league not in LEAGUES:
                raise ValueError(f"unknown league slug: {league}")
            key = (kickoff.isoformat(), league, row["home"].strip(), row["away"].strip())
            if key in seen:
                raise ValueError("duplicate match key")
            seen.add(key)
            item = dict(row)
            item["_kickoff_utc"] = kickoff.isoformat()
            item["_lock_evidence"] = lock_evidence
            item["_probabilities"] = probs
            is_settled = validate_settlement(row)
            checked.append(item)
            if is_settled:
                settled.append(item)
        except Exception as exc:
            rejected.append({"csv_line": i, "reason": str(exc)})

    by_league = defaultdict(list)
    for row in settled:
        by_league[row["league"].strip().lower()].append(row)
    per_league = {league: score_metrics(by_league[league]) for league in sorted(LEAGUES)}
    metrics = score_metrics(settled)
    metrics.update({
        "exact_score_accuracy": None,
        "top3_exact_score_accuracy": None,
        "goal_mae": None,
        "unavailable_reason": "Published predictions.csv contains 1X2 probabilities and final scores, but no per-score probability grid or predicted goal means.",
    })

    report = {
        "source": "The Open Model",
        "source_url": args.url,
        "attribution": "Data: The Open Model (theopenmodel.com), CC BY 4.0",
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
        "http_status": source_status,
        "sha256": digest,
        "row_count": len(rows),
        "pre_kickoff_valid_rows": len(checked),
        "rejected_rows": len(rejected),
        "settled_rows": len(settled),
        "unsettled_valid_rows": len(checked) - len(settled),
        "snapshot_commit_checks": snapshot_commits,
        "snapshot_commit_errors": snapshot_commit_errors,
        "league_coverage_rows": {league: sum(r["league"].strip().lower() == league for r in checked) for league in sorted(LEAGUES)},
        "metrics": metrics,
        "per_league_metrics": per_league,
        "scope": "EXTERNAL_BENCHMARK_ONLY; NOT_A_PRODUCTION_MODEL; NOT_MERGED_WITH_INTERNAL_TRACKS",
        "rejected": rejected,
    }

    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    raw_path = out / f"predictions_{stamp}_{digest[:12]}.csv"
    report_path = out / f"audit_{stamp}_{digest[:12]}.json"
    raw_path.write_bytes(raw)
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: report[k] for k in (
        "retrieved_at_utc", "sha256", "row_count", "pre_kickoff_valid_rows",
        "rejected_rows", "settled_rows", "unsettled_valid_rows",
        "league_coverage_rows", "metrics", "per_league_metrics", "snapshot_commit_errors", "scope"
    )}, indent=2, ensure_ascii=False))
    print(f"RAW_SNAPSHOT={raw_path}")
    print(f"AUDIT_REPORT={report_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
