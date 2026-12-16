#!/usr/bin/env python3
"""Append prior-season OpenFootball results to a runner-local QA workbook only.

The canonical workbook is copied and hash-checked. Historical rows are used as
Form-only history; xG fields stay null. Only matches involving a team present in
the current-season workbook are appended. No source names are fuzzy-matched.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import shutil
from collections import Counter
from datetime import date
from pathlib import Path

from openpyxl import load_workbook

from offline_model_engine import load_matches, normalize_name

LEAGUES = ("Premier League", "La Liga", "Bundesliga", "Serie A", "Ligue 1")
DEFAULT_EVALUATION_FROM = date(2026, 7, 1)


def read_aliases(workbook: Path) -> dict:
    wb = load_workbook(workbook, read_only=True, data_only=True)
    aliases = {}
    if "Takim_Adi_Denetimi" in wb.sheetnames:
        rows = list(wb["Takim_Adi_Denetimi"].iter_rows(values_only=True))
        if rows:
            idx = {str(v).strip(): i for i, v in enumerate(rows[0]) if v is not None}
            required = ("Lig", "Kaynak takım adı", "Standart eşleşme anahtarı")
            if all(k in idx for k in required):
                for row in rows[1:]:
                    league, source_name, canonical = (row[idx[k]] for k in required)
                    if league is not None and source_name is not None and canonical is not None:
                        aliases[(str(league), str(source_name))] = str(canonical)
    wb.close()
    return aliases


def row_key(row, aliases):
    league = str(row["league"])
    home = str(row["home"]).strip()
    away = str(row["away"]).strip()
    return (
        str(row["date"]), league,
        normalize_name(aliases.get((league, home), home)),
        normalize_name(aliases.get((league, away), away)),
    )


def prepare(workbook: Path, history_csv: Path, output: Path,
            evaluation_from: date = DEFAULT_EVALUATION_FROM) -> dict:
    canonical_sha_before = hashlib.sha256(workbook.read_bytes()).hexdigest()
    aliases = read_aliases(workbook)
    all_workbook_rows = load_matches(workbook)
    current = [r for r in all_workbook_rows if r["date"] >= evaluation_from]
    current_teams = {league: set() for league in LEAGUES}
    existing_by_key = {}
    for row in all_workbook_rows:
        league = row["league"]
        key = row_key({
            "date": row["date"].isoformat(), "league": league,
            "home": row["home"], "away": row["away"],
        }, aliases)
        score = (int(row["hg"]), int(row["ag"]))
        if key in existing_by_key and existing_by_key[key] != score:
            raise ValueError(f"Conflicting duplicate match already in workbook: {key}")
        existing_by_key[key] = score
    for row in current:
        league = row["league"]
        if league not in current_teams:
            continue
        current_teams[league].update((normalize_name(row["home_key"]), normalize_name(row["away_key"])))

    historical = []
    with history_csv.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        required = {"date", "league", "home", "away", "home_goals", "away_goals", "source", "season"}
        if not required.issubset(set(reader.fieldnames or [])):
            raise ValueError(f"OpenFootball CSV missing columns: {sorted(required - set(reader.fieldnames or []))}")
        for row in reader:
            if row["league"] not in LEAGUES:
                continue
            match_date = date.fromisoformat(row["date"])
            if match_date >= evaluation_from:
                continue
            if row.get("season") != "2025-26" or row.get("source") != "OpenFootball":
                raise ValueError("Historical source/season mismatch; expected OpenFootball 2025-26")
            historical.append({
                "date": match_date.isoformat(), "league": row["league"],
                "home": row["home"].strip(), "away": row["away"].strip(),
                "home_goals": int(row["home_goals"]), "away_goals": int(row["away_goals"]),
                "source": row["source"], "season": row["season"],
            })

    seen = set()
    additions = []
    skipped_no_current_team = 0
    skipped_duplicate = 0
    alias_mapped = 0
    for row in historical:
        key = row_key(row, aliases)
        league = row["league"]
        if key[2] in current_teams[league] or key[3] in current_teams[league]:
            pass
        else:
            skipped_no_current_team += 1
            continue
        if key in seen:
            raise ValueError(f"Duplicate OpenFootball historical match key: {key}")
        seen.add(key)
        if key in existing_by_key:
            if existing_by_key[key] != (row["home_goals"], row["away_goals"]):
                raise ValueError(f"OpenFootball score conflicts with workbook for match key: {key}")
            skipped_duplicate += 1
            continue
        if (league, row["home"]) in aliases or (league, row["away"]) in aliases:
            alias_mapped += 1
        additions.append(row)

    shutil.copy2(workbook, output)
    wb = load_workbook(output)
    if "Mac_Duzeyi" not in wb.sheetnames:
        raise ValueError("Mac_Duzeyi sheet missing")
    ws = wb["Mac_Duzeyi"]
    headers = [str(c.value).strip() if c.value is not None else "" for c in ws[1]]
    required_headers = ["Lig", "Tarih", "Ev Sahibi", "Deplasman", "Ev Gol", "Dep Gol", "Ev xG", "Dep xG"]
    missing = [name for name in required_headers if name not in headers]
    if missing:
        raise ValueError(f"QA workbook missing columns: {missing}")
    idx = {name: headers.index(name) for name in required_headers}
    source_col = next((headers.index(x) for x in ("Veri Kaynağı", "Kaynak", "Source") if x in headers), None)
    season_col = next((headers.index(x) for x in ("Sezon", "Season") if x in headers), None)
    for row in additions:
        values = [None] * len(headers)
        values[idx["Lig"]] = row["league"]
        values[idx["Tarih"]] = date.fromisoformat(row["date"])
        values[idx["Ev Sahibi"]] = row["home"]
        values[idx["Deplasman"]] = row["away"]
        values[idx["Ev Gol"]] = row["home_goals"]
        values[idx["Dep Gol"]] = row["away_goals"]
        values[idx["Ev xG"]] = None
        values[idx["Dep xG"]] = None
        if source_col is not None:
            values[source_col] = "OpenFootball CC0-1.0"
        if season_col is not None:
            values[season_col] = "2025-26"
        ws.append(values)
    wb.save(output)
    wb.close()

    canonical_sha_after = hashlib.sha256(workbook.read_bytes()).hexdigest()
    if canonical_sha_before != canonical_sha_after:
        raise RuntimeError("Canonical workbook changed during QA preparation")
    manifest = {
        "schema": "phase1-prior-season-form-history-qa-v1",
        "source": "OpenFootball", "source_license": "CC0-1.0",
        "source_csv_sha256": hashlib.sha256(history_csv.read_bytes()).hexdigest(),
        "evaluation_from": evaluation_from.isoformat(),
        "historical_rows_read": len(historical),
        "historical_rows_appended": len(additions),
        "historical_rows_skipped_no_current_team": skipped_no_current_team,
        "historical_rows_skipped_duplicate": skipped_duplicate,
        "rows_with_workbook_alias_match": alias_mapped,
        "appended_by_league": dict(Counter(x["league"] for x in additions)),
        "current_season_team_counts": {k: len(v) for k, v in current_teams.items()},
        "canonical_sha256_before": canonical_sha_before,
        "canonical_sha256_after": canonical_sha_after,
        "qa_copy_sha256": hashlib.sha256(output.read_bytes()).hexdigest(),
        "canonical_workbook_modified": False,
        "xg_fields_for_history": "NULL; results-only Form history",
        "history_rows_are_evaluation_targets": False,
    }
    output.with_suffix(".manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(manifest, ensure_ascii=False))
    return manifest


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--workbook", required=True)
    parser.add_argument("--history-csv", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--evaluation-from", default=DEFAULT_EVALUATION_FROM.isoformat())
    args = parser.parse_args()
    prepare(Path(args.workbook), Path(args.history_csv), Path(args.out),
            date.fromisoformat(args.evaluation_from))


if __name__ == "__main__":
    main()
