#!/usr/bin/env python3
"""Build unverified historical team-season candidates from pinned OpenFootball CC0 results.

This is a candidate inventory only. It never assigns canonical IDs or marks
historical memberships VERIFIED; those require season-specific official evidence.
"""
from __future__ import annotations
import argparse
import csv
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from canonical_team_registry import normalize_alias, read_csv

LEAGUE_CODES = {"Premier League": "PL", "La Liga": "LL", "Bundesliga": "BL", "Serie A": "SA", "Ligue 1": "L1"}
FIELDS = ["league_code", "league", "season", "source_team_name", "candidate_status",
          "canonical_team_id", "suggested_team_id", "suggestion_reason",
          "source_license", "source_repository", "source_commit", "source_path",
          "source_sha256", "source_url"]

def build_candidates(csv_path: Path, manifest_path: Path,
                     current_teams_path: Path, current_aliases_path: Path):
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("license") != "CC0-1.0":
        raise ValueError("Historical candidate input must be explicitly CC0-1.0")
    sources = manifest.get("sources")
    if not isinstance(sources, dict):
        raise ValueError("OpenFootball source manifest is missing")
    current_teams = read_csv(current_teams_path)
    current_aliases = read_csv(current_aliases_path)
    team_ids = {row["team_id"] for row in current_teams}
    exact_aliases = defaultdict(set)
    alias_statuses = defaultdict(set)
    for row in current_aliases:
        key = (row["league_code"], normalize_alias(row["alias"]))
        if row["team_id"] not in team_ids:
            raise ValueError(f"Alias points to unknown team ID: {key}")
        if row.get("status") not in {"VERIFIED", "UNVERIFIED"}:
            continue
        exact_aliases[key].add(row["team_id"])
        alias_statuses[(key, row["team_id"])].add(row.get("status", "UNVERIFIED"))
    if not current_teams or not current_aliases:
        raise ValueError("Current-season canonical roster is empty")

    grouped = defaultdict(set)
    with csv_path.open("r", encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            league = (row.get("league") or "").strip()
            season = (row.get("season") or "").strip()
            if league not in LEAGUE_CODES or not season:
                raise ValueError(f"Unsupported or missing league-season: {league!r} {season!r}")
            for name in (row.get("home"), row.get("away")):
                name = (name or "").strip()
                if not name:
                    raise ValueError(f"Empty team name in {league} {season}")
                grouped[(league, season)].add(name)

    candidates = []
    for (league, season), names in sorted(grouped.items()):
        league_code = LEAGUE_CODES[league]
        source = sources.get(league, {}).get(season)
        if not isinstance(source, dict):
            raise ValueError(f"Missing pinned source manifest: {league} {season}")
        digest = source.get("sha256", "")
        if not re.fullmatch(r"[0-9a-f]{64}", digest):
            raise ValueError(f"Invalid source SHA-256: {league} {season}")
        if source.get("coverage_status") not in {"COMPLETE", "SHORTENED_SEASON_COMPLETE"}:
            raise ValueError(f"Unaccepted source coverage: {league} {season}")
        for name in sorted(names, key=lambda x: (normalize_alias(x), x.casefold())):
            alias_key = (league_code, normalize_alias(name))
            alias_candidates = exact_aliases.get(alias_key, set())
            suggested = next(iter(alias_candidates)) if len(alias_candidates) == 1 else ""
            if len(alias_candidates) > 1:
                suggestion_reason = "AMBIGUOUS_ALIAS_CANDIDATE"
            elif not suggested:
                suggestion_reason = "NO_ALIAS_CANDIDATE"
            elif "UNVERIFIED" in alias_statuses[(alias_key, suggested)]:
                suggestion_reason = "EXACT_ALIAS_CANDIDATE_UNVERIFIED"
            else:
                suggestion_reason = "EXACT_ALIAS_CANDIDATE_VERIFIED"
            candidates.append({
                "league_code": league_code, "league": league, "season": season,
                "source_team_name": name, "candidate_status": "UNVERIFIED",
                "canonical_team_id": "", "suggested_team_id": suggested,
                "suggestion_reason": suggestion_reason,
                "source_license": "CC0-1.0", "source_repository": source.get("repository", ""),
                "source_commit": source.get("commit", ""), "source_path": source.get("path", ""),
                "source_sha256": digest, "source_url": source.get("url", ""),
            })
    identities = [(r["league_code"], r["season"], normalize_alias(r["source_team_name"])) for r in candidates]
    if len(identities) != len(set(identities)):
        raise ValueError("Duplicate normalized historical team-season candidate")
    summary = {
        "schema": "historical-team-membership-candidates-v1",
        "license": "CC0-1.0", "season_start": manifest.get("season_start"),
        "season_end": manifest.get("season_end"), "candidate_rows": len(candidates),
        "verified_canonical_assignments": 0,
        "exact_alias_suggestions": sum(bool(r["suggested_team_id"]) for r in candidates),
        "verified_alias_suggestions": sum(r["suggestion_reason"] == "EXACT_ALIAS_CANDIDATE_VERIFIED" for r in candidates),
        "unverified_alias_suggestions": sum(r["suggestion_reason"] == "EXACT_ALIAS_CANDIDATE_UNVERIFIED" for r in candidates),
        "ambiguous_alias_candidates": sum(r["suggestion_reason"] == "AMBIGUOUS_ALIAS_CANDIDATE" for r in candidates),
        "no_alias_candidates": sum(r["suggestion_reason"] == "NO_ALIAS_CANDIDATE" for r in candidates),
        "by_league": {}, "by_league_season": {},
        "status": "CANDIDATES_ONLY_UNVERIFIED",
    }
    for code in LEAGUE_CODES.values():
        summary["by_league"][code] = sum(r["league_code"] == code for r in candidates)
    for league, season in sorted(grouped):
        code = LEAGUE_CODES[league]
        summary["by_league_season"][f"{code}:{season}"] = sum(
            r["league_code"] == code and r["season"] == season for r in candidates
        )
    return candidates, summary

def write_candidates(candidates, summary, out_csv: Path, out_json: Path):
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    with out_csv.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(candidates)
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--current-teams", type=Path, required=True)
    parser.add_argument("--current-aliases", type=Path, required=True)
    parser.add_argument("--out-csv", type=Path, required=True)
    parser.add_argument("--out-summary", type=Path, required=True)
    args = parser.parse_args()
    candidates, summary = build_candidates(args.csv, args.manifest, args.current_teams, args.current_aliases)
    write_candidates(candidates, summary, args.out_csv, args.out_summary)
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
