#!/usr/bin/env python3
"""Create exact-identity, as-of PitchAPI xG features for upcoming reconciled fixtures.

All outputs are written to a caller-provided private temporary directory. No
raw provider payloads, team features, or workbook contents are committed.
"""
from __future__ import annotations
import argparse, csv, json
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

from pitchapi_team_strength_builder import build

LEAGUE_ALIASES = {
    "premier league": "Premier League",
    "epl": "Premier League",
    "laliga": "La Liga",
    "la liga": "La Liga",
    "bundesliga": "Bundesliga",
    "serie a": "Serie A",
    "serie a tim": "Serie A",
    "ligue 1": "Ligue 1",
    "ligue 1 uber eats": "Ligue 1",
}
TARGET_LEAGUES = {"Premier League", "La Liga", "Bundesliga", "Serie A", "Ligue 1"}

def parse_utc(value):
    if not value:
        return None
    try:
        d = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        if d.tzinfo is None:
            return None
        return d.astimezone(timezone.utc)
    except Exception:
        return None

def truth(value):
    return str(value).strip().casefold() in {"1", "true", "yes", "y"}

def adapt(matches_path: Path, fixtures_path: Path, out_dir: Path):
    payload = json.loads(matches_path.read_text(encoding="utf-8"))
    if payload.get("schema") != "pitchapi-match-team-xg-v1":
        raise ValueError("Unexpected PitchAPI normalized schema")
    now = datetime.now(timezone.utc)
    team_ids = defaultdict(set)
    canonical_matches = []
    for m in payload.get("matches", []):
        league = LEAGUE_ALIASES.get(str(m.get("league") or "").strip().casefold())
        if league not in TARGET_LEAGUES:
            continue
        item = dict(m)
        item["provider_league"] = m.get("league")
        item["league"] = league
        canonical_matches.append(item)
        for side in ("home", "away"):
            name, tid = item.get(f"{side}_team"), item.get(f"{side}_team_id")
            if name and tid:
                team_ids[(league, str(name).strip())].add(str(tid))
    canonical_path = out_dir / "normalized_match_xg_canonical.json"
    canonical_path.write_text(json.dumps({**payload, "matches": canonical_matches},
                                         ensure_ascii=False, indent=2), encoding="utf-8")

    fixture_rows, rejected = [], []
    with fixtures_path.open(encoding="utf-8-sig", newline="") as f:
        source_rows = list(csv.DictReader(f))
    for fx in source_rows:
        league = LEAGUE_ALIASES.get(str(fx.get("league") or "").strip().casefold())
        if league not in TARGET_LEAGUES:
            continue
        kickoff = parse_utc(fx.get("espn_kickoff_utc")) or parse_utc(fx.get("kickoff_utc"))
        if not kickoff or kickoff <= now or truth(fx.get("is_completed")):
            continue
        # Require the independent ESPN fixture crosswalk before producing a
        # model feature row. No fuzzy name matching is allowed.
        if not str(fx.get("espn_event_id") or "").strip() or not truth(fx.get("espn_reconciliation_eligible")):
            rejected.append({"fixture": fx.get("match_key"), "reason": "FIXTURE_NOT_CROSS_SOURCE_RECONCILED"})
            continue
        home, away = str(fx.get("home_team") or "").strip(), str(fx.get("away_team") or "").strip()
        home_ids = team_ids.get((league, home), set())
        away_ids = team_ids.get((league, away), set())
        if len(home_ids) != 1 or len(away_ids) != 1 or next(iter(home_ids), None) == next(iter(away_ids), None):
            rejected.append({"fixture": fx.get("match_key"), "reason": "EXACT_PROVIDER_TEAM_ID_UNRESOLVED",
                             "home_id_candidates": sorted(home_ids), "away_id_candidates": sorted(away_ids)})
            continue
        fixture_rows.append({
            "fixture_id": fx.get("match_key"),
            "league": league, "home": home, "away": away,
            "home_team_id": next(iter(home_ids)), "away_team_id": next(iter(away_ids)),
            "kickoff_utc": kickoff.isoformat().replace("+00:00", "Z"),
            "input_cutoff_utc": now.isoformat().replace("+00:00", "Z"),
            "espn_event_id": fx.get("espn_event_id"),
            "fixture_snapshot_sha256": fx.get("primary_snapshot_sha256"),
        })
    fixture_path = out_dir / "upcoming_reconciled_fixtures.csv"
    fields = ["fixture_id","league","home","away","home_team_id","away_team_id",
              "kickoff_utc","input_cutoff_utc","espn_event_id","fixture_snapshot_sha256"]
    with fixture_path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields); w.writeheader(); w.writerows(fixture_rows)

    model_path = out_dir / "pitchapi_team_strength_inputs.json"
    result = build(canonical_path, fixture_path)
    model_path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    reasons = Counter(x.get("reason", "UNKNOWN") for x in rejected)
    reasons.update(x.get("reason", "UNKNOWN") for x in result.get("rejections", []))
    return {
        "status": "FEATURES_READY" if result.get("team_strength") else "NO_ELIGIBLE_FEATURES",
        "fixtures_in_source": len(source_rows),
        "upcoming_fixtures_considered": sum(
            1 for fx in source_rows
            if (parse_utc(fx.get("espn_kickoff_utc")) or parse_utc(fx.get("kickoff_utc")))
            and (parse_utc(fx.get("espn_kickoff_utc")) or parse_utc(fx.get("kickoff_utc"))) > now
        ),
        "cross_source_reconciled_fixtures": len(fixture_rows),
        "fixture_rejections": len(rejected),
        "team_strength_rows": len(result.get("team_strength", [])),
        "feature_rejections": len(result.get("rejections", [])),
        "rejection_reasons": dict(reasons),
        "feature_window_last_n": result.get("window_last_n"),
        "minimum_games": result.get("minimum_games"),
        "source": "pitchapi_only",
        "point_in_time_rule": "completed kickoff < target kickoff AND observed_at_utc <= input_cutoff_utc",
        "private_output_only": True,
        "output_file": str(model_path),
    }

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--matches", required=True)
    p.add_argument("--fixtures", required=True)
    p.add_argument("--out-dir", required=True)
    a = p.parse_args()
    out = Path(a.out_dir); out.mkdir(parents=True, exist_ok=True)
    result = adapt(Path(a.matches), Path(a.fixtures), out)
    (out / "feature_build_summary.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False))
    # A lack of eligible fixtures/features is a visible coverage result, not a
    # failed provider ingestion. Schema/programming errors still fail the job.

if __name__ == "__main__":
    main()
