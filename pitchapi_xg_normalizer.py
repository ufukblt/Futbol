#!/usr/bin/env python3
"""Normalize private PitchAPI snapshots into auditable match-level team xG.

The script emits values only to the caller-selected output path. Do not commit
its output or raw provider payloads to a public repository.
"""
from __future__ import annotations
import argparse, hashlib, json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

TARGET_LEAGUES_BY_ID = {
    "l_4WFCIZ": "Premier League",
    "l_0ErfuF": "La Liga",
    "l_1Isor4": "Bundesliga",
    "l_0ALvwF": "Serie A",
    "l_3FJFUl": "Ligue 1",
}

def number(value):
    if value is None or isinstance(value, bool):
        return None
    try:
        n = float(value)
    except (TypeError, ValueError):
        return None
    return n if n >= 0 and n < float("inf") else None

def read_payload(root: Path, record):
    p = root / "raw" / (record["source_key"].replace("/", "__").replace(":", "_") + ".json")
    if not p.is_file():
        return None
    raw = p.read_bytes()
    if hashlib.sha256(raw).hexdigest() != record.get("sha256"):
        raise ValueError(f"SHA256 mismatch: {record.get('source_key')}")
    return json.loads(raw.decode("utf-8"))

def payload_shape(payload):
    """Return structural diagnostics only; never copy provider payload values."""
    if not isinstance(payload, dict):
        return {"payload_type": type(payload).__name__}
    data = payload.get("data")
    result = {"top_level_keys": sorted(str(k) for k in payload.keys()),
              "data_type": type(data).__name__}
    if isinstance(data, dict):
        result["data_keys"] = sorted(str(k) for k in data.keys())
        for key in ("periods", "shots", "events", "items", "results", "shot_events"):
            if key in data:
                value = data[key]
                result[f"{key}_type"] = type(value).__name__
                if isinstance(value, list):
                    result[f"{key}_count"] = len(value)
                    if value and isinstance(value[0], dict):
                        result[f"{key}_first_item_keys"] = sorted(str(k) for k in value[0].keys())
    elif isinstance(data, list):
        result["data_count"] = len(data)
        if data and isinstance(data[0], dict):
            result["data_first_item_keys"] = sorted(str(k) for k in data[0].keys())
    return result


def normalize(snapshot: Path):
    manifest = json.loads((snapshot / "manifest.json").read_text(encoding="utf-8"))
    records = {r.get("source_key"): r for r in manifest.get("records", [])}
    output, rejects, shot_rows = [], [], []
    for key, shot_record in records.items():
        if not key.startswith("matches/") or not key.endswith("/shots"):
            continue
        match_id = key.split("/")[1]
        summary_record = records.get(f"matches/{match_id}")
        if not summary_record or shot_record.get("http_status") != 200 or summary_record.get("http_status") != 200:
            rejects.append({"match_id": match_id, "reason": "MISSING_OR_NON_200_ENDPOINT"})
            continue
        summary = read_payload(snapshot, summary_record)
        shots_payload = read_payload(snapshot, shot_record)
        if not isinstance(summary, dict) or not isinstance(summary.get("data"), dict):
            rejects.append({"match_id": match_id, "reason": "INVALID_MATCH_SUMMARY"})
            continue
        d = summary["data"]
        home, away = d.get("home_team"), d.get("away_team")
        if not isinstance(home, dict) or not isinstance(away, dict) or not home.get("id") or not away.get("id") or home["id"] == away["id"]:
            rejects.append({"match_id": match_id, "reason": "TEAM_IDENTITY_UNRESOLVED"})
            continue
        league = d.get("league") if isinstance(d.get("league"), dict) else {}
        league_id = str(league.get("id") or "")
        canonical_league = TARGET_LEAGUES_BY_ID.get(league_id)
        if not canonical_league:
            rejects.append({"match_id": match_id, "reason": "NON_TARGET_COMPETITION_ID",
                            "league_id": league_id, "provider_league_name": league.get("name")})
            continue
        shot_data = shots_payload.get("data") if isinstance(shots_payload, dict) else None
        if not isinstance(shot_data, dict):
            rejects.append({"match_id": match_id, "reason": "SHOT_SCHEMA_INVALID", "payload_shape": payload_shape(shots_payload)})
            continue
        if "periods" not in shot_data:
            rejects.append({"match_id": match_id, "reason": "SHOT_SCHEMA_INVALID", "payload_shape": payload_shape(shots_payload)})
            continue
        periods = shot_data.get("periods")
        if periods is None:
            rejects.append({"match_id": match_id, "reason": "SHOT_DATA_UNAVAILABLE", "payload_shape": payload_shape(shots_payload)})
            continue
        if not isinstance(periods, list):
            rejects.append({"match_id": match_id, "reason": "SHOT_SCHEMA_INVALID", "payload_shape": payload_shape(shots_payload)})
            continue
        totals = {home["id"]: 0.0, away["id"]: 0.0}
        npxg_totals = {home["id"]: 0.0, away["id"]: 0.0}
        penalty_totals = {home["id"]: 0.0, away["id"]: 0.0}
        npxg_complete_by_team = {home["id"]: True, away["id"]: True}
        counts = {home["id"]: 0, away["id"]: 0}
        missing_xg = 0
        unknown_team = 0
        malformed = 0
        total_shots = 0
        match_shots = []
        for period_index, period in enumerate(periods):
            arr = period.get("shots") if isinstance(period, dict) else None
            if not isinstance(arr, list):
                malformed += 1
                continue
            period_name = period.get("period") if isinstance(period, dict) else None
            for shot_index, shot in enumerate(arr):
                if not isinstance(shot, dict):
                    malformed += 1
                    continue
                total_shots += 1
                tid = shot.get("team_id")
                if tid not in totals:
                    unknown_team += 1
                    continue
                counts[tid] += 1
                xg = number(shot.get("expected_goals"))
                if xg is None:
                    missing_xg += 1
                else:
                    totals[tid] += xg
                    situation = shot.get("situation")
                    if isinstance(situation, str) and situation.strip():
                        if situation.strip().casefold() == "penalty":
                            penalty_totals[tid] += xg
                        else:
                            npxg_totals[tid] += xg
                    else:
                        npxg_complete_by_team[tid] = False
                    minute_value = shot.get("minute")
                    try:
                        minute_value = int(minute_value) if minute_value is not None else None
                    except (TypeError, ValueError):
                        minute_value = None
                    shot_provider_id = shot.get("id") or shot.get("shot_id")
                    shot_key = f"{period_index}:{shot_provider_id if shot_provider_id is not None else 'noid'}:{shot_index}"
                    match_shots.append({
                        "match_id": match_id,
                        "shot_key": shot_key,
                        "period_index": period_index,
                        "period": str(period_name) if period_name is not None else None,
                        "minute": minute_value,
                        "team_id": str(tid),
                        "player_id": str(shot.get("player_id")) if shot.get("player_id") is not None else None,
                        "x": number(shot.get("x")),
                        "y": number(shot.get("y")),
                        "expected_goals": xg,
                        "situation": str(situation) if situation is not None else None,
                        "result": str(shot.get("result")) if shot.get("result") is not None else None,
                        "shot_payload_sha256": shot_record.get("sha256"),
                        "observed_at_utc": shot_record.get("retrieved_at_utc"),
                    })
        if total_shots == 0:
            rejects.append({"match_id": match_id, "reason": "NO_SHOTS_REPORTED"})
            continue
        if unknown_team or malformed or missing_xg:
            rejects.append({"match_id": match_id, "reason": "INCOMPLETE_SHOT_COVERAGE",
                            "shots": total_shots, "missing_xg": missing_xg,
                            "unknown_team": unknown_team, "malformed": malformed})
            continue
        status = d.get("status")
        home_goals_raw = number(d.get("score_home"))
        away_goals_raw = number(d.get("score_away"))
        score_complete = (home_goals_raw is not None and away_goals_raw is not None
                          and home_goals_raw.is_integer() and away_goals_raw.is_integer())
        if status not in ("finished", "ended", "full_time"):
            rejects.append({"match_id": match_id, "reason": "MATCH_NOT_FINISHED", "status": status})
            continue
        output.append({
            "match_id": match_id, "league_id": league_id, "league": canonical_league,
            "provider_league_name": league.get("name"),
            "date": d.get("date"), "time_utc": d.get("time_utc"),
            "status": status,
            "home_goals": int(home_goals_raw) if score_complete else None,
            "away_goals": int(away_goals_raw) if score_complete else None,
            "score_complete": bool(score_complete),
            "home_team_id": home["id"], "home_team": home.get("name"),
            "away_team_id": away["id"], "away_team": away.get("name"),
            "home_xg": round(totals[home["id"]], 6),
            "away_xg": round(totals[away["id"]], 6),
            "home_npxg": round(npxg_totals[home["id"]], 6) if npxg_complete_by_team[home["id"]] else None,
            "away_npxg": round(npxg_totals[away["id"]], 6) if npxg_complete_by_team[away["id"]] else None,
            "home_penalty_xg": round(penalty_totals[home["id"]], 6) if npxg_complete_by_team[home["id"]] else None,
            "away_penalty_xg": round(penalty_totals[away["id"]], 6) if npxg_complete_by_team[away["id"]] else None,
            "npxg_complete": all(npxg_complete_by_team.values()),
            "home_shots": counts[home["id"]], "away_shots": counts[away["id"]],
            "shots_total": total_shots,
            "source": "pitchapi_shot_expected_goals",
            "observed_at_utc": shot_record.get("retrieved_at_utc"),
            "shot_payload_sha256": shot_record.get("sha256"),
            "match_payload_sha256": summary_record.get("sha256"),
            "xg_complete": True
        })
        shot_rows.extend(match_shots)
    output.sort(key=lambda x: (x.get("date") or "", x["match_id"]))
    shot_rows.sort(key=lambda x: (x["match_id"], x["period_index"], x["shot_key"]))
    return {
        "schema": "pitchapi-match-team-xg-v1",
        "created_at_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "source_window": manifest.get("window"),
        "matches_normalized": len(output),
        "matches_rejected": len(rejects),
        "matches": output,
        "shots": shot_rows,
        "rejections": rejects
    }

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--snapshot", required=True, help="Private collector output directory")
    ap.add_argument("--out", required=True, help="Private normalized JSON output path")
    args = ap.parse_args()
    result = normalize(Path(args.snapshot))
    target = Path(args.out)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: result[k] for k in ("schema", "source_window", "matches_normalized", "matches_rejected")}))
    if result["matches_normalized"] == 0:
        raise SystemExit("No complete match-level xG records; model ingestion remains blocked.")

if __name__ == "__main__":
    main()
