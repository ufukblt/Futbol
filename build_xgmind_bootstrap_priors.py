#!/usr/bin/env python3
"""Build point-in-time xG priors from the preserved 2026-12-04 XG Mind snapshot.

The bootstrap is a CC BY 4.0, source-attributed team-state snapshot. It is not
refreshed automatically. Use only for fixtures after snapshot retrieval and
only while each team's latest xG match is within the configured age limit.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
from datetime import date, datetime, timezone
from pathlib import Path

from collect_xgmind_archive import build_alias_index, parse_utc, utc_now

ROOT = Path(__file__).resolve().parent
DEFAULT_CSV = ROOT / "data/xgmind/bootstrap_team_state_2026-12-04.csv"
DEFAULT_MANIFEST = ROOT / "data/xgmind/bootstrap_team_state_2026-12-04.manifest.json"
DEFAULT_ALIASES = ROOT / "team_alias_registry_v64.json"
LEAGUES = {"Premier League", "La Liga", "Bundesliga", "Serie A", "Ligue 1"}
LEAGUE_IDS = {
    "Premier League": "premier_league", "La Liga": "la_liga",
    "Bundesliga": "bundesliga", "Serie A": "serie_a", "Ligue 1": "ligue_1",
}
REQUIRED = {
    "league", "team_source_name", "valid_xg_matches_total", "valid_xg_matches_last10",
    "xg_for_avg_last10", "xg_against_avg_last10", "latest_xg_match_date",
}


def read_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames or not REQUIRED.issubset(set(reader.fieldnames)):
            raise ValueError("bootstrap CSV schema is incomplete")
        return list(reader)


def read_fixtures(path):
    required = {"league", "kickoff_utc", "home_team_id", "away_team_id"}
    with open(path, encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames or not required.issubset(set(reader.fieldnames)):
            raise ValueError("normalized fixture CSV schema is incomplete")
        return list(reader)


def load_bootstrap(csv_path=DEFAULT_CSV, manifest_path=DEFAULT_MANIFEST,
                   aliases_path=DEFAULT_ALIASES):
    manifest = json.loads(Path(manifest_path).read_text(encoding="utf-8"))
    if manifest.get("schema") != "xgmind-team-state-bootstrap-v1":
        raise ValueError("unsupported XG Mind bootstrap manifest")
    if manifest.get("license") != "CC BY 4.0":
        raise ValueError("XG Mind bootstrap licence is not approved")
    payload = Path(csv_path).read_bytes()
    digest = hashlib.sha256(payload).hexdigest()
    if digest != manifest.get("bootstrap_csv_sha256"):
        raise ValueError("XG Mind bootstrap CSV SHA-256 mismatch")
    registry = json.loads(Path(aliases_path).read_text(encoding="utf-8"))
    retrieved = parse_utc(manifest["source_snapshot_retrieved_utc"])
    baseline = manifest.get("league_xg_baselines", {})
    if baseline.get("source") != "XG Mind public CC BY 4.0 archive":
        raise ValueError("XG Mind league baseline source is missing or unapproved")
    if baseline.get("source_sha256") is None or len(str(baseline["source_sha256"])) != 64:
        raise ValueError("XG Mind league baseline source hash is invalid")
    parse_utc(baseline["retrieved_at_utc"])
    baseline_values = baseline.get("values", {})
    for league in LEAGUES:
        item = baseline_values.get(league, {})
        for key in ("avg_xg_home", "avg_xg_away"):
            value = float(item.get(key, 0))
            if not math.isfinite(value) or value <= 0:
                raise ValueError(f"invalid XG Mind league baseline: {league}/{key}")
    rows = read_csv(csv_path)
    if len(rows) != int(manifest.get("team_count", -1)):
        raise ValueError("XG Mind bootstrap team count mismatch")

    seen = set()
    output = []
    for row in rows:
        league = row["league"]
        if league not in LEAGUES:
            raise ValueError(f"unexpected bootstrap league: {league}")
        team = row["team_source_name"].strip()
        alias_index = build_alias_index(registry, league)
        team_key = alias_index.get(__import__("collect_xgmind_archive").norm(team))
        if not team_key:
            raise ValueError(f"unresolved exact XG Mind team alias: {league}/{team}")
        key = (league, team_key)
        if key in seen:
            raise ValueError(f"duplicate XG Mind bootstrap team: {league}/{team_key}")
        seen.add(key)
        total = int(row["valid_xg_matches_total"])
        last10 = int(row["valid_xg_matches_last10"])
        xg_for, xg_against = float(row["xg_for_avg_last10"]), float(row["xg_against_avg_last10"])
        if total < last10 or last10 != 10:
            raise ValueError(f"invalid last-10 xG count for {league}/{team}")
        if not all(math.isfinite(v) and v >= 0 for v in (xg_for, xg_against)):
            raise ValueError(f"invalid xG value for {league}/{team}")
        latest = date.fromisoformat(row["latest_xg_match_date"])
        if latest >= retrieved.date():
            raise ValueError(f"bootstrap includes same-day/future xG for {league}/{team}")
        output.append({
            "league": league, "team_source_name": team, "canonical_team_key": team_key,
            "valid_xg_matches_total": total, "valid_xg_matches_last10": last10,
            "xg_for_avg_last10": xg_for, "xg_against_avg_last10": xg_against,
            "latest_xg_match_date": latest, "snapshot_retrieved_utc": retrieved,
            "source": "xgmind_bootstrap_2026-12-04",
            "license": manifest["license"], "source_sha256": manifest["source_raw_sha256"],
        })
    expected = sum(manifest.get("teams_by_league", {}).values())
    if len(output) != expected:
        raise ValueError("XG Mind bootstrap league counts do not sum to team count")
    return output, manifest


def predict_xgmind_bootstrap(league, home_name, away_name, teams, manifest, registry,
                              input_cutoff_utc, kickoff_utc, max_xg_age_days=45,
                              min_lambda=0.15, max_lambda=4.0):
    """Return a source-pure XGMind xG forecast input, or None when any PIT gate fails."""
    if not input_cutoff_utc or not kickoff_utc:
        return None
    try:
        cutoff = parse_utc(input_cutoff_utc)
        kickoff = parse_utc(kickoff_utc)
        team_snapshot = parse_utc(manifest["source_snapshot_retrieved_utc"])
        baselines = manifest["league_xg_baselines"]
        baseline_snapshot = parse_utc(baselines["retrieved_at_utc"])
    except (KeyError, TypeError, ValueError):
        return None
    if cutoff >= kickoff or team_snapshot > cutoff or baseline_snapshot > cutoff:
        return None
    values = baselines.get("values", {}).get(league)
    if not values:
        return None
    try:
        base_home = float(values["avg_xg_home"])
        base_away = float(values["avg_xg_away"])
    except (KeyError, TypeError, ValueError):
        return None
    if not all(math.isfinite(v) and v > 0 for v in (base_home, base_away)):
        return None

    alias_index = build_alias_index(registry, league)
    home_key = alias_index.get(__import__("collect_xgmind_archive").norm(home_name))
    away_key = alias_index.get(__import__("collect_xgmind_archive").norm(away_name))
    if not home_key or not away_key or home_key == away_key:
        return None
    team_index = {(r["league"], r["canonical_team_key"]): r for r in teams}
    home = team_index.get((league, home_key))
    away = team_index.get((league, away_key))
    if not home or not away:
        return None

    def fresh(team):
        age = (kickoff.date() - team["latest_xg_match_date"]).days
        return age if (team["latest_xg_match_date"] < kickoff.date()
                       and 0 <= age <= max_xg_age_days
                       and team["valid_xg_matches_last10"] == 10) else None

    home_age, away_age = fresh(home), fresh(away)
    if home_age is None or away_age is None:
        return None
    lh = home["xg_for_avg_last10"] * away["xg_against_avg_last10"] / base_home
    la = away["xg_for_avg_last10"] * home["xg_against_avg_last10"] / base_away
    lh = min(max_lambda, max(min_lambda, lh))
    la = min(max_lambda, max(min_lambda, la))
    return {
        "lambda_home": round(lh, 6), "lambda_away": round(la, 6),
        "input_source": "xgmind_bootstrap_last10",
        "source_snapshot_ids": [manifest["source_raw_sha256"], baselines["source_sha256"]],
        "observed_at_utc": [manifest["source_snapshot_retrieved_utc"], baselines["retrieved_at_utc"]],
        "home_prior_valid_matches": home["valid_xg_matches_last10"],
        "away_prior_valid_matches": away["valid_xg_matches_last10"],
        "home_latest_xg_match_date": home["latest_xg_match_date"].isoformat(),
        "away_latest_xg_match_date": away["latest_xg_match_date"].isoformat(),
        "home_xg_age_days": home_age, "away_xg_age_days": away_age,
        "league_avg_xg_home": base_home, "league_avg_xg_away": base_away,
        "license": manifest["license"],
    }


def build_priors(fixtures, teams, manifest, max_xg_age_days=45, input_cutoff_utc=None):
    team_index = {(r["league"], r["canonical_team_key"]): r for r in teams}
    snapshot = parse_utc(manifest["source_snapshot_retrieved_utc"])
    input_cutoff = parse_utc(input_cutoff_utc) if input_cutoff_utc else utc_now()
    output = []
    for fixture in fixtures:
        league = fixture.get("league", "")
        kickoff = parse_utc(fixture.get("kickoff_utc", ""))
        base = {
            "fixture_id": fixture.get("canonical_match_id") or fixture.get("match_key", ""),
            "league": league, "kickoff_utc": kickoff.isoformat().replace("+00:00", "Z"),
            "home_team_id": fixture.get("home_team_id", ""),
            "away_team_id": fixture.get("away_team_id", ""),
            "home_team": fixture.get("home_team") or fixture.get("home") or "",
            "away_team": fixture.get("away_team") or fixture.get("away") or "",
            "xg_source": "xgmind_bootstrap_2026-12-04",
            "xg_snapshot_retrieved_utc": snapshot.isoformat().replace("+00:00", "Z"),
            "xg_source_sha256": manifest["source_raw_sha256"],
            "xg_license": manifest["license"],
            "input_cutoff_utc": input_cutoff.isoformat().replace("+00:00", "Z"),
            "source_event_id": fixture.get("espn_event_id", ""),
            "fixture_source_sha256": fixture.get("primary_snapshot_sha256", ""),
            "fixture_source_retrieved_at_utc": fixture.get("primary_retrieved_at_utc", ""),
        }
        if input_cutoff >= kickoff:
            output.append({**base, "eligibility": "INPUT_CUTOFF_NOT_PRE_KICKOFF"})
            continue
        if snapshot > input_cutoff:
            output.append({**base, "eligibility": "SNAPSHOT_NOT_AVAILABLE_AT_INPUT_CUTOFF"})
            continue
        if snapshot >= kickoff:
            output.append({**base, "eligibility": "SNAPSHOT_NOT_PRE_KICKOFF"})
            continue
        prefix = LEAGUE_IDS.get(league)
        home_id = str(fixture.get("home_team_id", ""))
        away_id = str(fixture.get("away_team_id", ""))
        if not prefix or not home_id.startswith(prefix + ":") or not away_id.startswith(prefix + ":"):
            output.append({**base, "eligibility": "INVALID_FIXTURE_IDENTITY"})
            continue
        home = team_index.get((league, home_id.split(":", 1)[1]))
        away = team_index.get((league, away_id.split(":", 1)[1]))
        if not home or not away:
            output.append({**base, "eligibility": "UNMATCHED_TEAM"})
            continue

        def stats(team):
            age = (kickoff.date() - team["latest_xg_match_date"]).days
            if team["latest_xg_match_date"] >= kickoff.date():
                return None
            if age < 0 or age > max_xg_age_days or team["valid_xg_matches_last10"] != 10:
                return None
            return age

        home_age, away_age = stats(home), stats(away)
        if home_age is None or away_age is None:
            output.append({**base, "eligibility": "INSUFFICIENT_OR_STALE_XG"})
            continue
        output.append({
            **base,
            "home_prior_xg_for_avg10": f'{home["xg_for_avg_last10"]:.6f}',
            "home_prior_xg_against_avg10": f'{home["xg_against_avg_last10"]:.6f}',
            "away_prior_xg_for_avg10": f'{away["xg_for_avg_last10"]:.6f}',
            "away_prior_xg_against_avg10": f'{away["xg_against_avg_last10"]:.6f}',
            "home_prior_valid_matches": home["valid_xg_matches_last10"],
            "away_prior_valid_matches": away["valid_xg_matches_last10"],
            "home_latest_xg_match_date": home["latest_xg_match_date"].isoformat(),
            "away_latest_xg_match_date": away["latest_xg_match_date"].isoformat(),
            "home_xg_age_days": home_age, "away_xg_age_days": away_age,
            "eligibility": "ELIGIBLE_BOOTSTRAP_XG",
        })
    return output


def write_csv(path, rows):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = list(dict.fromkeys(key for row in rows for key in row))
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def run(fixtures_path, out_dir, csv_path=DEFAULT_CSV, manifest_path=DEFAULT_MANIFEST,
        aliases_path=DEFAULT_ALIASES, max_xg_age_days=45, input_cutoff_utc=None):
    teams, manifest = load_bootstrap(csv_path, manifest_path, aliases_path)
    fixtures = read_fixtures(fixtures_path)
    input_cutoff = parse_utc(input_cutoff_utc) if input_cutoff_utc else utc_now()
    priors = build_priors(fixtures, teams, manifest, max_xg_age_days, input_cutoff.isoformat())
    out_dir = Path(out_dir)
    write_csv(out_dir / "prior_features.csv", priors)
    summary = {
        "schema": "xgmind-bootstrap-prior-report-v1",
        "source_snapshot_retrieved_utc": manifest["source_snapshot_retrieved_utc"],
        "source_raw_sha256": manifest["source_raw_sha256"],
        "input_cutoff_utc": input_cutoff.isoformat().replace("+00:00", "Z"),
        "license": manifest["license"], "team_count": len(teams),
        "fixture_count": len(fixtures),
        "eligibility_counts": {
            status: sum(r["eligibility"] == status for r in priors)
            for status in sorted({r["eligibility"] for r in priors})
        },
        "max_xg_age_days": max_xg_age_days,
        "model_ingestion_enabled": False,
    }
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "manifest.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return summary


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--fixtures", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--bootstrap", default=str(DEFAULT_CSV))
    parser.add_argument("--manifest", default=str(DEFAULT_MANIFEST))
    parser.add_argument("--aliases", default=str(DEFAULT_ALIASES))
    parser.add_argument("--max-xg-age-days", type=int, default=45)
    parser.add_argument("--input-cutoff-utc", help="Explicit forecast input cutoff; defaults to current UTC")
    args = parser.parse_args()
    print(json.dumps(run(args.fixtures, args.out, args.bootstrap, args.manifest,
                         args.aliases, args.max_xg_age_days, args.input_cutoff_utc), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
