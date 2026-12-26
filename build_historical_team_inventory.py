#!/usr/bin/env python3
"""Build a fail-closed historical team/season inventory from the pinned CC0 results cohort.

This is a curation aid, not a verified historical roster. A name is assigned a
canonical team ID only when the league-scoped explicit alias registry resolves
it to exactly one team. Historical season membership remains UNVERIFIED until
an independent official/authoritative source cross-check is recorded.
"""
from __future__ import annotations
import argparse, csv, json, hashlib
from collections import defaultdict
from pathlib import Path
from canonical_team_registry import normalize_alias, read_csv

LEAGUE_CODES = {
    "Premier League": "PL", "La Liga": "LL", "Bundesliga": "BL",
    "Serie A": "SA", "Ligue 1": "L1",
}

def build_inventory(results: list[dict[str, str]], aliases: list[dict[str, str]]) -> list[dict[str, str]]:
    alias_index: dict[tuple[str, str], set[str]] = defaultdict(set)
    for row in aliases:
        league = (row.get("league_code") or "").strip()
        name = normalize_alias(row.get("alias", ""))
        team_id = (row.get("team_id") or "").strip()
        if league and name and team_id and (row.get("status") or "").upper() in {"VERIFIED", "UNVERIFIED"}:
            alias_index[(league, name)].add(team_id)

    counts: dict[tuple[str, str, str], dict[str, int]] = defaultdict(lambda: {"home": 0, "away": 0})
    for row in results:
        league = (row.get("league") or "").strip()
        season = (row.get("season") or "").strip()
        if league not in LEAGUE_CODES or not season:
            raise ValueError(f"unsupported or missing league/season: {league!r}/{season!r}")
        for side in ("home", "away"):
            team = (row.get(side) or "").strip()
            if not team:
                raise ValueError(f"missing {side} team in {league} {season}")
            counts[(league, season, team)][side] += 1

    output = []
    for (league, season, team), appearances in sorted(counts.items()):
        code = LEAGUE_CODES[league]
        candidates = alias_index.get((code, normalize_alias(team)), set())
        candidate_id = next(iter(candidates)) if len(candidates) == 1 else ""
        candidate_status = "UNIQUE_ALIAS_CANDIDATE" if candidate_id else ("AMBIGUOUS_ALIAS" if candidates else "NO_ALIAS")
        matching_alias_statuses = { (a.get("status") or "").upper() for a in aliases if (a.get("league_code") or "").strip() == code and normalize_alias(a.get("alias", "")) == normalize_alias(team) and (a.get("team_id") or "").strip() == candidate_id }
        if candidate_id and "UNVERIFIED" in matching_alias_statuses:
            candidate_status = "UNVERIFIED_ALIAS_CANDIDATE"
        # A current-season alias is not proof of historical identity. Keep the
        # canonical ID blank until a season-specific independent cross-check.
        resolved = ""
        identity_status = "UNVERIFIED"
        output.append({
            "league": league,
            "league_code": code,
            "season": season,
            "source_team_name": team,
            "normalized_name": normalize_alias(team),
            "home_appearances": str(appearances["home"]),
            "away_appearances": str(appearances["away"]),
            "total_appearances": str(appearances["home"] + appearances["away"]),
            "canonical_team_id": resolved,
            "candidate_team_id": candidate_id,
            "candidate_identity_status": candidate_status,
            "identity_status": identity_status,
            "membership_status": "UNVERIFIED",
            "membership_evidence": "OpenFootball CC0 results participation only; independent season roster cross-check required",
            "source": "OpenFootball",
            "source_license": "CC0-1.0",
        })
    return output

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", type=Path, required=True)
    ap.add_argument("--aliases", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    results = read_csv(args.results)
    aliases = read_csv(args.aliases)
    rows = build_inventory(results, aliases)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    fields = list(rows[0]) if rows else [
        "league","league_code","season","source_team_name","normalized_name",
        "home_appearances","away_appearances","total_appearances","canonical_team_id",
        "identity_status","membership_status","membership_evidence","source","source_license"
    ]
    with args.out.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps({
        "status": "PASS" if rows else "EMPTY",
        "historical_team_season_rows": len(rows),
        "canonical_identity_resolved": 0,
        "unique_alias_candidates": sum(r["candidate_identity_status"] == "UNIQUE_ALIAS_CANDIDATE" for r in rows),
        "unverified_alias_candidates": sum(r["candidate_identity_status"] == "UNVERIFIED_ALIAS_CANDIDATE" for r in rows),
        "ambiguous_aliases": sum(r["candidate_identity_status"] == "AMBIGUOUS_ALIAS" for r in rows),
        "no_alias_candidates": sum(r["candidate_identity_status"] == "NO_ALIAS" for r in rows),
        "canonical_identity_unverified": len(rows),
        "historical_membership_verified": 0,
        "historical_membership_unverified": len(rows),
        "csv_sha256": hashlib.sha256(args.out.read_bytes()).hexdigest(),
        "note": "No historical membership is marked VERIFIED from OpenFootball alone."
    }, ensure_ascii=False, indent=2))
    return 0 if rows else 1

if __name__ == "__main__":
    raise SystemExit(main())
