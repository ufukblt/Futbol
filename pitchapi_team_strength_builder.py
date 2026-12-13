#!/usr/bin/env python3
"""Build point-in-time, venue-specific PitchAPI team xG inputs from normalized matches.

Input data is private. This builder emits private model_inputs.json and never
fetches data or changes frozen forecasts.
"""
from __future__ import annotations
import argparse, csv, hashlib, json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

MIN_GAMES = 3
WINDOW = 5
MAX_AGE_HOURS = 168

def dt(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Missing timestamp")
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("Timestamp must include timezone")
    return parsed.astimezone(timezone.utc)

def build(normalized_path: Path, fixtures_path: Path):
    payload = json.loads(normalized_path.read_text(encoding="utf-8"))
    if payload.get("schema") != "pitchapi-match-team-xg-v1":
        raise ValueError("Unsupported normalized match xG schema")
    matches = [m for m in payload.get("matches", []) if m.get("xg_complete") is True]
    with fixtures_path.open(encoding="utf-8-sig", newline="") as handle:
        fixtures = list(csv.DictReader(handle))
    output, rejected, used = [], [], {}
    reused_team_venue_features = 0
    for fx in fixtures:
        required = ("league", "home", "away", "home_team_id", "away_team_id", "kickoff_utc", "input_cutoff_utc")
        missing = [k for k in required if not (fx.get(k) or "").strip()]
        if missing:
            rejected.append({"fixture": fx.get("fixture_id"), "reason": "MISSING_FIXTURE_FIELDS", "fields": missing})
            continue
        kickoff, cutoff = dt(fx["kickoff_utc"]), dt(fx["input_cutoff_utc"])
        if cutoff >= kickoff:
            rejected.append({"fixture": fx.get("fixture_id"), "reason": "CUTOFF_NOT_BEFORE_KICKOFF"})
            continue
        for venue, team_id, team_name in (
            ("home", fx["home_team_id"].strip(), fx["home"].strip()),
            ("away", fx["away_team_id"].strip(), fx["away"].strip())
        ):
            key = (fx["league"].strip(), team_id, venue)
            if key in used:
                previous = used[key]
                if previous["team"] != team_name:
                    rejected.append({"fixture": fx.get("fixture_id"), "reason": "TEAM_ID_NAME_CONFLICT",
                                     "team_id": team_id, "fixture_team": team_name,
                                     "provider_team": previous["team"]})
                elif previous["cutoff"] != cutoff:
                    rejected.append({"fixture": fx.get("fixture_id"),
                                     "reason": "DUPLICATE_TEAM_VENUE_CUTOFF_CONFLICT",
                                     "team_id": team_id, "venue": venue})
                else:
                    # Reuse the first PIT-safe row for this exact league/team/venue
                    # and snapshot cutoff; the model engine keys features this way.
                    reused_team_venue_features += 1
                continue
            candidates = []
            names = set()
            for m in matches:
                if m.get("league") != fx["league"].strip():
                    continue
                side = "home" if venue == "home" else "away"
                if m.get(f"{side}_team_id") != team_id:
                    continue
                if m.get(f"{side}_team") != team_name:
                    names.add(m.get(f"{side}_team"))
                    continue
                try:
                    match_time = dt(m.get("time_utc"))
                    observed = dt(m.get("observed_at_utc"))
                except Exception:
                    continue
                if match_time >= kickoff or observed > cutoff:
                    continue
                if match_time > cutoff:
                    continue
                candidates.append((match_time, observed, m))
            if names:
                rejected.append({"fixture": fx.get("fixture_id"), "reason": "TEAM_ID_NAME_CONFLICT",
                                 "team_id": team_id, "fixture_team": team_name, "provider_names": sorted(str(n) for n in names)})
                continue
            candidates.sort(key=lambda x: x[0], reverse=True)
            chosen = candidates[:WINDOW]
            if len(chosen) < MIN_GAMES:
                rejected.append({"fixture": fx.get("fixture_id"), "reason": "INSUFFICIENT_VENUE_HISTORY",
                                 "team_id": team_id, "venue": venue, "games": len(chosen)})
                continue
            latest_observed = max(x[1] for x in chosen)
            age = (cutoff - latest_observed).total_seconds() / 3600
            if age < 0 or age > MAX_AGE_HOURS:
                rejected.append({"fixture": fx.get("fixture_id"), "reason": "STALE_PROVIDER_SNAPSHOT",
                                 "team_id": team_id, "venue": venue, "age_hours": round(age, 2)})
                continue
            for _, _, m in chosen:
                used_hashes = (m.get("shot_payload_sha256"), m.get("match_payload_sha256"))
                if not all(isinstance(h, str) and len(h) == 64 for h in used_hashes):
                    raise ValueError(f"Missing source hash for match {m.get('match_id')}")
            hashes = sorted(h for _, _, m in chosen for h in (m["shot_payload_sha256"], m["match_payload_sha256"]))
            digest = hashlib.sha256("|".join(hashes).encode()).hexdigest()
            xf_values, xa_values = [], []
            nxf_values, nxa_values, penalty_for_values, penalty_against_values = [], [], [], []
            npxg_complete = True
            for _, _, m in chosen:
                if venue == "home":
                    xf_values.append(float(m["home_xg"])); xa_values.append(float(m["away_xg"]))
                    if m.get("npxg_complete") is True and m.get("home_npxg") is not None and m.get("away_npxg") is not None:
                        nxf_values.append(float(m["home_npxg"])); nxa_values.append(float(m["away_npxg"]))
                        penalty_for_values.append(float(m["home_penalty_xg"])); penalty_against_values.append(float(m["away_penalty_xg"]))
                    else:
                        npxg_complete = False
                else:
                    xf_values.append(float(m["away_xg"])); xa_values.append(float(m["home_xg"]))
                    if m.get("npxg_complete") is True and m.get("away_npxg") is not None and m.get("home_npxg") is not None:
                        nxf_values.append(float(m["away_npxg"])); nxa_values.append(float(m["home_npxg"]))
                        penalty_for_values.append(float(m["away_penalty_xg"])); penalty_against_values.append(float(m["home_penalty_xg"]))
                    else:
                        npxg_complete = False
            output.append({
                "league": fx["league"].strip(), "team": team_name, "team_id": team_id,
                "venue": venue, "competition_scope": "league_only",
                "xg_for": round(sum(xf_values) / len(xf_values), 6),
                "xg_against": round(sum(xa_values) / len(xa_values), 6),
                "npxg_for": round(sum(nxf_values) / len(nxf_values), 6) if npxg_complete and len(nxf_values) == len(chosen) else None,
                "npxg_against": round(sum(nxa_values) / len(nxa_values), 6) if npxg_complete and len(nxa_values) == len(chosen) else None,
                "penalty_xg_for": round(sum(penalty_for_values) / len(penalty_for_values), 6) if npxg_complete and len(penalty_for_values) == len(chosen) else None,
                "penalty_xg_against": round(sum(penalty_against_values) / len(penalty_against_values), 6) if npxg_complete and len(penalty_against_values) == len(chosen) else None,
                "npxg_complete": bool(npxg_complete and len(nxf_values) == len(chosen)),
                "games": len(chosen), "observed_at_utc": latest_observed.isoformat().replace("+00:00", "Z"),
                "source_snapshot_sha256": digest,
                "source_match_ids": [m["match_id"] for _, _, m in chosen],
                "source": "pitchapi_team_last5"
            })
            used[key] = {"team": team_name, "cutoff": cutoff}
    return {
        "schema": "pitchapi-team-strength-input-v1",
        "competition_scope": "league_only",
        "created_at_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "window_last_n": WINDOW, "minimum_games": MIN_GAMES,
        "team_strength": output, "rejections": rejected,
        "reused_team_venue_features": reused_team_venue_features,
        "fixtures_read": len(fixtures)
    }

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--matches", required=True, help="Private pitchapi-match-team-xg-v1 JSON")
    ap.add_argument("--fixtures", required=True, help="CSV: league,home,away,home_team_id,away_team_id,kickoff_utc,input_cutoff_utc")
    ap.add_argument("--out", required=True, help="Private model_inputs.json path")
    args = ap.parse_args()
    result = build(Path(args.matches), Path(args.fixtures))
    target = Path(args.out); target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"schema": result["schema"], "fixtures_read": result["fixtures_read"],
                      "team_strength_rows": len(result["team_strength"]),
                      "rejections": len(result["rejections"])}))
    if not result["team_strength"]:
        raise SystemExit("No eligible team xG inputs; model ingestion remains blocked.")

if __name__ == "__main__":
    main()
