#!/usr/bin/env python3
"""Fetch and audit The Open Model's public prediction ledger.

This is an isolated external benchmark only. It does not write to Supabase,
model inputs, canonical archives, or prediction-lock tables.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

URL = "https://theopenmodel.com/data/predictions.csv"
REQUIRED = {
    "kickoff", "league", "home", "away", "pHome", "pDraw", "pAway",
    "modelPick", "lockedOn", "homeGoals", "awayGoals", "result", "correct",
}
OUTCOMES = ("home", "draw", "away")


def parse_time(value: str) -> datetime:
    value = value.strip().replace("Z", "+00:00")
    dt = datetime.fromisoformat(value)
    if dt.tzinfo is None:
        raise ValueError(f"timestamp lacks timezone: {value}")
    return dt.astimezone(timezone.utc)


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
    text = raw.decode("utf-8-sig")
    rows = list(csv.DictReader(text.splitlines()))
    headers = set(rows[0].keys()) if rows else set()
    missing = sorted(REQUIRED - headers)
    if missing:
        raise SystemExit(f"SCHEMA_UNVERIFIED: missing columns: {missing}")

    checked = []
    rejected = []
    for i, row in enumerate(rows, start=2):
        try:
            kickoff = parse_time(row["kickoff"])
            locked = parse_time(row["lockedOn"])
            probs = [float(row["pHome"]), float(row["pDraw"]), float(row["pAway"])]
            if any(not math.isfinite(p) or p < 0 or p > 1 for p in probs):
                raise ValueError("invalid probability")
            if abs(sum(probs) - 1.0) > 0.015:
                raise ValueError("probabilities do not sum to 1")
            if locked >= kickoff:
                raise ValueError("prediction lock is not strictly pre-kickoff")
            item = dict(row)
            item["_kickoff_utc"] = kickoff.isoformat()
            item["_locked_utc"] = locked.isoformat()
            item["_probabilities"] = probs
            checked.append(item)
        except Exception as exc:
            rejected.append({"csv_line": i, "reason": str(exc)})

    settled = [r for r in checked if r["result"].strip().lower() in OUTCOMES]
    n = len(settled)
    accuracy = sum(r["modelPick"].strip().lower() == r["result"].strip().lower() for r in settled) / n if n else None
    brier = None
    logloss = None
    if n:
        brier_sum = 0.0
        log_sum = 0.0
        for r in settled:
            actual = r["result"].strip().lower()
            p = r["_probabilities"]
            brier_sum += sum((p[j] - (1.0 if OUTCOMES[j] == actual else 0.0)) ** 2 for j in range(3))
            actual_p = p[OUTCOMES.index(actual)]
            log_sum += -math.log(max(actual_p, 1e-15))
        brier = brier_sum / n
        logloss = log_sum / n

    report = {
        "source": "The Open Model",
        "source_url": args.url,
        "attribution": "Data: The Open Model (theopenmodel.com), CC BY 4.0",
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
        "http_status": source_status,
        "sha256": digest,
        "row_count": len(rows),
        "pre_kickoff_lock_valid_rows": len(checked),
        "rejected_rows": len(rejected),
        "settled_rows": n,
        "metrics": {
            "1x2_top_pick_accuracy": accuracy,
            "1x2_multiclass_brier": brier,
            "1x2_log_loss": logloss,
            "exact_score_accuracy": None,
            "top3_exact_score_accuracy": None,
            "goal_mae": None,
            "unavailable_reason": "Published predictions.csv exposes 1X2 probabilities and final scores, but no exact-score probability grid or predicted goal means.",
        },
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
        "retrieved_at_utc", "sha256", "row_count", "pre_kickoff_lock_valid_rows",
        "rejected_rows", "settled_rows", "metrics", "scope"
    )}, indent=2, ensure_ascii=False))
    print(f"RAW_SNAPSHOT={raw_path}")
    print(f"AUDIT_REPORT={report_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
