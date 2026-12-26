#!/usr/bin/env python3
"""Build a runner-local, independently cross-checked Bundesliga results supplement.

OpenLigaDB (ODbL 1.0) is the primary supplemental result source; ESPN is used
only as an independent score/fixture cross-check. The canonical workbook is
never modified. Only rows agreeing on date, home/away identity and score in
both sources are appended to a temporary QA copy, with xG left blank.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import shutil
import unicodedata
from collections import Counter, defaultdict
from datetime import date, datetime, timezone
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from openpyxl import load_workbook
from offline_model_engine import load_matches, normalize_name

OPENLIGADB_URL = "https://api.openligadb.de/getmatchdata/bl1/2026"
ESPN_SLUG = "ger.1"
SEASON_START = date(2026, 7, 1)
USER_AGENT = "FutbolPhase1Audit/1.0 (+https://github.com/ufukblt/Futbol)"


# Explicit, deterministic ESPN/OpenLigaDB name variants. No fuzzy matching.
TEAM_ALIASES = {
    "bayern munich": "fc bayern munchen",
    "fc bayern munich": "fc bayern munchen",
    "bayern munchen": "fc bayern munchen",
    "fc bayern munchen": "fc bayern munchen",
    "mainz": "1 fsv mainz 05",
    "mainz 05": "1 fsv mainz 05",
    "paderborn": "sc paderborn 07",
    "fc paderborn": "sc paderborn 07",
    "union berlin": "1 fc union berlin",
    "fc union berlin": "1 fc union berlin",
    "elversberg": "sv 07 elversberg",
    "sv elversberg": "sv 07 elversberg",
    "bayer leverkusen": "bayer 04 leverkusen",
    "leverkusen": "bayer 04 leverkusen",
    "cologne": "1 fc koln",
    "fc cologne": "1 fc koln",
    "1 fc cologne": "1 fc koln",
    "fc koln": "1 fc koln",
    "fc koeln": "1 fc koln",
    "1 fc koeln": "1 fc koln",
    "koln": "1 fc koln",
    "hoffenheim": "tsg 1899 hoffenheim",
    "tsg hoffenheim": "tsg 1899 hoffenheim",
    "1899 hoffenheim": "tsg 1899 hoffenheim",
    "tsg 1899 hoffenheim": "tsg 1899 hoffenheim",
    "dortmund": "borussia dortmund",
    "hamburg": "hamburger sv",
    "hamburg sv": "hamburger sv",
    "freiburg": "sc freiburg",
    "sport club freiburg": "sc freiburg",
    "werder bremen": "sv werder bremen",
    "augsburg": "fc augsburg",
    "schalke": "fc schalke 04",
    "schalke 04": "fc schalke 04",
    "stuttgart": "vfb stuttgart",
    "leipzig": "rb leipzig",
}


def normalized_team(value: str) -> str:
    value = unicodedata.normalize("NFKD", str(value or ""))
    value = "".join(ch for ch in value if not unicodedata.combining(ch))
    value = value.casefold()
    key = re.sub(r"[^a-z0-9]+", " ", value).strip()
    return TEAM_ALIASES.get(key, key)


def fetch_json(url: str) -> tuple[object, bytes]:
    req = Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    with urlopen(req, timeout=30) as response:
        if response.status != 200:
            raise RuntimeError(f"HTTP_{response.status}: {url}")
        raw = response.read()
    return json.loads(raw.decode("utf-8")), raw


def field(obj: dict, *names):
    for name in names:
        if name in obj:
            return obj[name]
    return None


def openligadb_final_rows(payload: object) -> list[dict]:
    if not isinstance(payload, list):
        raise ValueError("OpenLigaDB response must be a JSON array")
    rows = []
    seen_ids = set()
    for item in payload:
        if not isinstance(item, dict):
            continue
        if field(item, "matchIsFinished", "MatchIsFinished") is not True:
            continue
        match_id = field(item, "matchID", "MatchID")
        if match_id is None or str(match_id) in seen_ids:
            raise ValueError("OpenLigaDB match ID missing or duplicated")
        seen_ids.add(str(match_id))
        try:
            kickoff_value = field(item, "matchDateTimeUTC", "MatchDateTimeUTC")
            kickoff = datetime.fromisoformat(str(kickoff_value).replace("Z", "+00:00"))
            if kickoff.tzinfo is None:
                raise ValueError("timezone missing")
            match_day = kickoff.astimezone(timezone.utc).date()
        except (TypeError, ValueError) as exc:
            raise ValueError(f"OpenLigaDB kickoff invalid for match {match_id}") from exc
        home_obj = field(item, "team1", "Team1") or {}
        away_obj = field(item, "team2", "Team2") or {}
        home = str(field(home_obj, "teamName", "TeamName") or "").strip()
        away = str(field(away_obj, "teamName", "TeamName") or "").strip()
        if not home or not away or normalized_team(home) == normalized_team(away):
            raise ValueError(f"OpenLigaDB team identity invalid for match {match_id}")
        results = field(item, "matchResults", "MatchResults")
        if not isinstance(results, list):
            results = []
        final = [r for r in results if isinstance(r, dict) and field(r, "resultTypeID", "ResultTypeID") == 2]
        if len(final) != 1:
            continue
        hg = field(final[0], "pointsTeam1", "PointsTeam1")
        ag = field(final[0], "pointsTeam2", "PointsTeam2")
        if (isinstance(hg, bool) or not isinstance(hg, int) or hg < 0 or
                isinstance(ag, bool) or not isinstance(ag, int) or ag < 0):
            raise ValueError(f"OpenLigaDB final score invalid for match {match_id}")
        rows.append({
            "source_match_id": str(match_id), "date": match_day.isoformat(),
            "home": home, "away": away, "home_goals": hg, "away_goals": ag,
            "home_key": normalized_team(home), "away_key": normalized_team(away),
            "source": "OpenLigaDB", "license": "ODbL-1.0",
        })
    keys = [(r["date"], r["home_key"], r["away_key"]) for r in rows]
    if len(keys) != len(set(keys)):
        raise ValueError("Duplicate OpenLigaDB canonical fixture keys")
    return sorted(rows, key=lambda r: (r["date"], r["home_key"], r["away_key"]))


def espn_day_rows(payload: object, day: str) -> list[dict]:
    if not isinstance(payload, dict) or not isinstance(payload.get("events"), list):
        raise ValueError(f"ESPN scoreboard events array missing for {day}")
    rows = []
    for event in payload["events"]:
        if not isinstance(event, dict):
            continue
        status = (event.get("status") or {}).get("type") or {}
        if status.get("completed") is not True:
            continue
        comp = (event.get("competitions") or [{}])[0]
        sides = {}
        for competitor in comp.get("competitors", []) or []:
            team = competitor.get("team") or {}
            side = competitor.get("homeAway")
            if side in ("home", "away"):
                try:
                    score = int(competitor.get("score"))
                except (TypeError, ValueError):
                    score = None
                sides[side] = {"name": team.get("displayName") or team.get("name"), "score": score}
        if set(sides) != {"home", "away"}:
            continue
        if not sides["home"]["name"] or not sides["away"]["name"]:
            continue
        if sides["home"]["score"] is None or sides["away"]["score"] is None:
            continue
        rows.append({
            "date": day, "home": str(sides["home"]["name"]).strip(),
            "away": str(sides["away"]["name"]).strip(),
            "home_goals": sides["home"]["score"], "away_goals": sides["away"]["score"],
            "home_key": normalized_team(sides["home"]["name"]),
            "away_key": normalized_team(sides["away"]["name"]),
        })
    return rows


def reconcile_sources(openliga_rows: list[dict], espn_by_day: dict[str, list[dict]]) -> dict:
    espn_index = defaultdict(list)
    for day_rows in espn_by_day.values():
        for row in day_rows:
            key = (row["date"], row["home_key"], row["away_key"])
            espn_index[key].append(row)
    verified, conflicts, unresolved = [], [], []
    for row in openliga_rows:
        key = (row["date"], row["home_key"], row["away_key"])
        candidates = espn_index.get(key, [])
        if len(candidates) != 1:
            unresolved.append({**row, "reason": "ESPN_EXACT_FIXTURE_NOT_UNIQUE"})
            continue
        other = candidates[0]
        if (row["home_goals"], row["away_goals"]) != (other["home_goals"], other["away_goals"]):
            conflicts.append({
                "date": row["date"], "home": row["home"], "away": row["away"],
                "openligadb_score": [row["home_goals"], row["away_goals"]],
                "espn_score": [other["home_goals"], other["away_goals"]],
                "reason": "SOURCE_SCORE_CONFLICT",
            })
            continue
        verified.append({**row, "crosscheck_source": "ESPN", "crosscheck_status": "EXACT_SCORE_MATCH"})
    return {"verified": verified, "conflicts": conflicts, "unresolved": unresolved}


def date_cluster_partition(rows: list[dict], minimum: int = 20) -> dict:
    by_date = defaultdict(int)
    for row in rows:
        by_date[row["date"]] += 1
    clusters = [(d, by_date[d]) for d in sorted(by_date)]
    n = sum(count for _, count in clusters)
    best = None
    for i in range(1, len(clusters) - 1):
        for j in range(i + 1, len(clusters)):
            sizes = (
                sum(x[1] for x in clusters[:i]),
                sum(x[1] for x in clusters[i:j]),
                sum(x[1] for x in clusters[j:]),
            )
            score = (min(sizes), -sum((x - n / 3) ** 2 for x in sizes))
            if best is None or score > best[0]:
                best = (score, i, j, sizes)
    feasible = bool(best and min(best[3]) >= minimum)
    return {
        "total_matches": n, "distinct_match_dates": len(clusters),
        "date_cluster_sizes": [count for _, count in clusters],
        "minimum_per_window": minimum,
        "three_windows_feasible_without_splitting_dates": feasible,
        "best_partition_counts": list(best[3]) if best else [],
        "best_partition_boundary_dates": [
            clusters[best[1] - 1][0], clusters[best[2] - 1][0]
        ] if best else [],
        "per_window_deficit": [max(0, minimum - x) for x in best[3]] if best else [],
    }


def load_workbook_team_aliases(workbook: Path) -> dict:
    wb = load_workbook(workbook, read_only=True, data_only=True)
    aliases = {}
    if "Takim_Adi_Denetimi" in wb.sheetnames:
        values = list(wb["Takim_Adi_Denetimi"].iter_rows(values_only=True))
        if values:
            headers = {str(v).strip(): i for i, v in enumerate(values[0]) if v is not None}
            required = ("Lig", "Kaynak takım adı", "Standart eşleşme anahtarı")
            if all(name in headers for name in required):
                for row in values[1:]:
                    if all(row[headers[name]] is not None for name in required):
                        aliases[(str(row[headers["Lig"]]), str(row[headers["Kaynak takım adı"]]))] = str(row[headers["Standart eşleşme anahtarı"]])
    wb.close()
    return aliases


def compare_with_workbook(workbook: Path, verified: list[dict], today: date | None = None) -> dict:
    today = today or datetime.now(timezone.utc).date()
    matches = load_matches(workbook)
    aliases = load_workbook_team_aliases(workbook)

    def provider_key(name):
        mapped = aliases.get(("Bundesliga", name))
        return normalized_team(mapped) if mapped else normalized_team(name)

    current = [r for r in matches if r["league"] == "Bundesliga" and SEASON_START <= r["date"] <= today]
    workbook_index = {}
    for row in current:
        key = (row["date"].isoformat(), normalized_team(row["home_key"]),
               normalized_team(row["away_key"]))
        workbook_index.setdefault(key, []).append(row)
    verified_keys = {}
    for row in verified:
        key = (row["date"], provider_key(row["home"]), provider_key(row["away"]))
        normalized_row = {**row, "home_key": key[1], "away_key": key[2]}
        if key in verified_keys:
            raise ValueError(f"Duplicate verified source fixture key: {key}")
        verified_keys[key] = normalized_row
    additions, conflicts, duplicates = [], [], []
    for key, row in verified_keys.items():
        existing = workbook_index.get(key, [])
        if not existing:
            additions.append(row)
        elif len(existing) > 1:
            duplicates.append({"date": row["date"], "home": row["home"], "away": row["away"], "reason": "WORKBOOK_DUPLICATE_KEY"})
        elif (int(existing[0]["hg"]), int(existing[0]["ag"])) != (row["home_goals"], row["away_goals"]):
            conflicts.append({"date": row["date"], "home": row["home"], "away": row["away"],
                              "workbook_score": [int(existing[0]["hg"]), int(existing[0]["ag"])],
                              "verified_score": [row["home_goals"], row["away_goals"]]})
    return {
        "workbook_bundesliga_current_season_matches": len(current),
        "verified_openligadb_espn_matches": len(verified),
        "verified_missing_from_workbook": len(additions),
        "verified_score_conflicts_with_workbook": conflicts,
        "duplicate_workbook_keys": duplicates,
        "supplement_rows": sorted(additions, key=lambda r: (r["date"], r["home_key"], r["away_key"])),
        "workbook_current_season_partition": date_cluster_partition([
            {"date": r["date"].isoformat()} for r in current
        ]),
        "supplemented_partition": date_cluster_partition(
            [{"date": r["date"].isoformat()} for r in current] +
            [{"date": r["date"]} for r in additions]
        ),
    }


def create_qa_workbook(source: Path, destination: Path, additions: list[dict]) -> dict:
    before = hashlib.sha256(source.read_bytes()).hexdigest()
    shutil.copy2(source, destination)
    wb = load_workbook(destination)
    if "Mac_Duzeyi" not in wb.sheetnames:
        raise ValueError("Mac_Duzeyi sheet missing")
    ws = wb["Mac_Duzeyi"]
    headers = [str(c.value).strip() if c.value is not None else "" for c in ws[1]]
    required = ["Lig", "Tarih", "Ev Sahibi", "Deplasman", "Ev Gol", "Dep Gol", "Ev xG", "Dep xG"]
    missing = [name for name in required if name not in headers]
    if missing:
        raise ValueError(f"QA workbook missing columns: {missing}")
    idx = {name: headers.index(name) + 1 for name in required}
    appended = 0
    for row in additions:
        values = [None] * len(headers)
        values[idx["Lig"] - 1] = "Bundesliga"
        values[idx["Tarih"] - 1] = date.fromisoformat(row["date"])
        values[idx["Ev Sahibi"] - 1] = row["home"]
        values[idx["Deplasman"] - 1] = row["away"]
        values[idx["Ev Gol"] - 1] = row["home_goals"]
        values[idx["Dep Gol"] - 1] = row["away_goals"]
        values[idx["Ev xG"] - 1] = None
        values[idx["Dep xG"] - 1] = None
        ws.append(values)
        appended += 1
    wb.save(destination)
    wb.close()
    after = hashlib.sha256(source.read_bytes()).hexdigest()
    if before != after:
        raise RuntimeError("Canonical workbook changed while creating QA copy")
    return {"canonical_sha256_before": before, "canonical_sha256_after": after,
            "qa_rows_appended": appended, "canonical_workbook_modified": False}


def run(workbook: Path, out: Path, qa_workbook: Path,
        fetcher=fetch_json, espn_fetcher=fetch_json, today: date | None = None) -> dict:
    today = today or datetime.now(timezone.utc).date()
    out.mkdir(parents=True, exist_ok=True)
    openliga_retrieved_at = datetime.now(timezone.utc).isoformat()
    openliga_payload, openliga_raw = fetcher(OPENLIGADB_URL)
    openliga_rows = openligadb_final_rows(openliga_payload)
    (out / "raw_openligadb.json").write_bytes(openliga_raw)
    dates = sorted({row["date"] for row in openliga_rows})
    espn_by_day, espn_manifest = {}, []
    for day in dates:
        url = f"https://site.api.espn.com/apis/site/v2/sports/soccer/{ESPN_SLUG}/scoreboard?{urlencode({'dates': day.replace('-', ''), 'limit': 500})}"
        payload, raw = espn_fetcher(url)
        espn_by_day[day] = espn_day_rows(payload, day)
        espn_manifest.append({"date": day, "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
                              "sha256": hashlib.sha256(raw).hexdigest(),
                              "bytes": len(raw), "events": len(espn_by_day[day])})
    reconciled = reconcile_sources(openliga_rows, espn_by_day)
    comparison = compare_with_workbook(workbook, reconciled["verified"], today=today)
    qa = create_qa_workbook(workbook, qa_workbook, comparison["supplement_rows"])
    openliga_sha = hashlib.sha256(openliga_raw).hexdigest()
    manifest = {
        "schema": "bundesliga-verified-results-supplement-v1",
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "season": "2026-27", "league": "Bundesliga",
        "openligadb": {"url": OPENLIGADB_URL, "license": "ODbL-1.0",
                       "retrieved_at_utc": openliga_retrieved_at, "retrieved_payload_sha256": openliga_sha,
                       "raw_payload_file": "raw_openligadb.json", "raw_payload_bytes": len(openliga_raw),
                       "rows_returned": len(openliga_payload) if isinstance(openliga_payload, list) else None,
                       "finished_rows_with_final_score": len(openliga_rows)},
        "espn_crosscheck": {"dates_queried": len(espn_manifest), "requests": espn_manifest,
                            "matched_verified_rows": len(reconciled["verified"])},
        "conflicts": reconciled["conflicts"],
        "unresolved": [{"date": r["date"], "home": r["home"], "away": r["away"], "reason": r["reason"]}
                       for r in reconciled["unresolved"]],
        "workbook_comparison": {k: v for k, v in comparison.items() if k != "supplement_rows"},
        "qa_copy": qa,
        "policy": "No canonical workbook rows were changed. Only exact date/home/away matches with identical OpenLigaDB and ESPN scores were appended to the runner-local QA copy. xG fields for additions remain null. No same-day date cluster is split.",
        "raw_provider_payloads_committed": False,
    }
    (out / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    with (out / "verified_supplement.csv").open("w", encoding="utf-8", newline="") as handle:
        fields = ["date", "league", "home", "away", "home_goals", "away_goals",
                  "source", "license", "crosscheck_source", "crosscheck_status"]
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows({k: r.get(k) for k in fields} for r in comparison["supplement_rows"])
    summary = {
        "openligadb_finished": len(openliga_rows),
        "espn_verified": len(reconciled["verified"]),
        "source_conflicts": len(reconciled["conflicts"]),
        "unresolved": len(reconciled["unresolved"]),
        "workbook_current_season_matches": comparison["workbook_bundesliga_current_season_matches"],
        "verified_missing_from_workbook": comparison["verified_missing_from_workbook"],
        "qa_rows_appended": qa["qa_rows_appended"],
        "original_partition": comparison["workbook_current_season_partition"],
        "supplemented_partition": comparison["supplemented_partition"],
        "canonical_workbook_modified": False,
    }
    print(json.dumps(summary, ensure_ascii=False))
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workbook", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--qa-workbook", required=True)
    args = parser.parse_args()
    run(Path(args.workbook), Path(args.out), Path(args.qa_workbook))


if __name__ == "__main__":
    main()
