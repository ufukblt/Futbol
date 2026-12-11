#!/usr/bin/env python3
"""Fetch StrikerAPI schedule IDs and reconcile to primary fixtures by strict exact keys only."""
from __future__ import annotations
import argparse, csv, hashlib, json, os
from datetime import datetime, timezone
from pathlib import Path
from strikerapi_collector import post, utc_now

def norm(value):
    # Conservative normalization only: case, accents and punctuation; no aliases or fuzzy match.
    import unicodedata, re
    value = unicodedata.normalize("NFKD", str(value or ""))
    value = "".join(ch for ch in value if not unicodedata.combining(ch))
    value = value.casefold()
    return re.sub(r"[^a-z0-9]+", " ", value).strip()

def read_fixtures(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    required = {"date", "league", "home_team", "away_team"}
    if not rows or not required.issubset(rows[0]):
        raise ValueError("CSV requires date,league,home_team,away_team")
    return rows

def reconcile(fixtures, games):
    index = {}
    for g in games:
        home = g.get("home") or {}
        away = g.get("away") or {}
        key = (str(g.get("date") or "")[:10], norm(home.get("name")), norm(away.get("name")))
        index.setdefault(key, []).append(g)
    results = []
    for row in fixtures:
        key = (str(row.get("date") or "")[:10], norm(row.get("home_team")), norm(row.get("away_team")))
        candidates = index.get(key, [])
        if len(candidates) == 1:
            g = candidates[0]
            results.append({**row, "striker_game_id": str(g.get("game_id") or ""),
                            "match_status": "MATCHED_EXACT_HOME_AWAY_DATE",
                            "striker_home_team_id": (g.get("home") or {}).get("team_id"),
                            "striker_away_team_id": (g.get("away") or {}).get("team_id"),
                            "striker_starts_at": g.get("starts_at")})
        elif len(candidates) > 1:
            results.append({**row, "striker_game_id": "", "match_status": "AMBIGUOUS_MULTIPLE_EXACT"})
        else:
            results.append({**row, "striker_game_id": "", "match_status": "UNMATCHED"})
    return results

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--fixtures", required=True, help="Primary fixture CSV: date,league,home_team,away_team")
    p.add_argument("--out", default="strikerapi_schedule")
    p.add_argument("--days", type=int, default=7)
    p.add_argument("--max-credits", type=int, default=2)
    a = p.parse_args()
    if a.days < 1 or a.days > 30:
        p.error("--days must be between 1 and 30")
    if a.max_credits < 2:
        p.error("get_schedule costs 2 credits; --max-credits must be >=2")
    key = os.environ.get("STRIKERAPI_API_KEY")
    if not key:
        p.error("Set STRIKERAPI_API_KEY as an environment variable or GitHub Actions secret.")
    fixtures = read_fixtures(a.fixtures)
    stamp = utc_now()
    payload, status, headers = post("get_schedule", {"days": a.days, "league": "soccer"}, key)
    data = payload.get("data", payload) if isinstance(payload, dict) else {}
    games = data.get("games", []) if isinstance(data, dict) else []
    results = reconcile(fixtures, games)
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
    (out / "schedule_raw.json").write_bytes(raw)
    with (out / "striker_id_crosswalk.csv").open("w", encoding="utf-8", newline="") as f:
        fields = list(dict.fromkeys(k for row in results for k in row))
        w = csv.DictWriter(f, fieldnames=fields); w.writeheader(); w.writerows(results)
    manifest = {"schema": "strikerapi-schedule-crosswalk-v1", "retrieved_at_utc": stamp,
                "http_status": status, "endpoint": "get_schedule", "estimated_credits_used": 2,
                "request_params": {"days": a.days, "league": "soccer"},
                "raw_sha256": hashlib.sha256(raw).hexdigest(), "schedule_games_returned": len(games),
                "fixtures_input": len(fixtures),
                "matched_exact": sum(x["match_status"] == "MATCHED_EXACT_HOME_AWAY_DATE" for x in results),
                "ambiguous": sum(x["match_status"] == "AMBIGUOUS_MULTIPLE_EXACT" for x in results),
                "unmatched": sum(x["match_status"] == "UNMATCHED" for x in results),
                "policy": "No fuzzy matching, no guessed aliases, no cross-source ID reuse. The primary fixture's league scope is retained; Striker schedule league is broad soccer."}
    (out / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(manifest, ensure_ascii=False))

if __name__ == "__main__":
    main()
