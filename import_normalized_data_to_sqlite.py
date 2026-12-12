#!/usr/bin/env python3
"""Import normalized CSV observations into the V64 SQLite evidence archive.

The importer is conservative and idempotent. It never invents provider hashes,
timestamps, xG, lineups, injuries or odds. Records without a valid source SHA-256
and timezone-aware capture timestamp are skipped with explicit counters.
"""
from __future__ import annotations
import argparse
import csv
import hashlib
import json
import math
import re
import sqlite3
import unicodedata
from datetime import datetime, timezone
from pathlib import Path
from canonical_match_id import canonical_match_id
from openfootball_reconciliation import canonical_team, load_registry, norm as normalize_team_name

LEAGUE_CODES = {
    "Premier League": ("premier_league", "GB"), "La Liga": ("la_liga", "ES"),
    "Bundesliga": ("bundesliga", "DE"), "Serie A": ("serie_a", "IT"),
    "Ligue 1": ("ligue_1", "FR"),
}
TEAM_STATS = {
    "home_shots": ("home", "shots"), "away_shots": ("away", "shots"),
    "home_shots_on_target": ("home", "shots_on_target"),
    "away_shots_on_target": ("away", "shots_on_target"),
    "home_fouls": ("home", "fouls"), "away_fouls": ("away", "fouls"),
    "home_corners": ("home", "corners"), "away_corners": ("away", "corners"),
    "home_yellow_cards": ("home", "yellow_cards"), "away_yellow_cards": ("away", "yellow_cards"),
    "home_red_cards": ("home", "red_cards"), "away_red_cards": ("away", "red_cards"),
}


def read_csv(path):
    with Path(path).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def aware_utc(value):
    if not value:
        raise ValueError("timestamp missing")
    parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("timestamp must be timezone-aware")
    return parsed.astimezone(timezone.utc)


def digest_id(*parts):
    return hashlib.sha256("|".join(str(x) for x in parts).encode("utf-8")).hexdigest()


def valid_sha(value):
    value = str(value or "").lower()
    return bool(re.fullmatch(r"[0-9a-f]{64}", value))


def numeric(value):
    try:
        number = float(value)
        return number if math.isfinite(number) else None
    except (TypeError, ValueError):
        return None


def team_id(league_id, league_name, name, source_name="Open-Matchday", registry=None):
    registry = registry or load_registry()
    canonical = canonical_team(league_name, source_name, name, registry)
    return f"{league_id}:{canonical}"


def alias_is_explicit(league_name, source_name, name, registry=None):
    registry = registry or load_registry()
    mapping = registry.get("aliases", {}).get(league_name, {}).get(source_name, {})
    key = normalize_team_name(name)
    return any(normalize_team_name(alias) == key for alias in mapping)


def snapshot_freshness(captured_at, now):
    age = (now - captured_at).total_seconds() / 3600
    if age < -5/60:
        return "FUTURE"
    if age > 72:
        return "STALE"
    return "FRESH"


def import_normalized(fixtures_path, observations_path, database_path, season="2026/27", now=None):
    now = now or datetime.now(timezone.utc)
    now = aware_utc(now.isoformat()) if isinstance(now, datetime) else aware_utc(now)
    fixtures = read_csv(fixtures_path)
    observations = read_csv(observations_path)
    alias_registry = load_registry()
    counts = {"fixtures_seen": len(fixtures), "fixtures_imported": 0,
              "observations_seen": len(observations), "observations_imported": 0,
              "observations_skipped_missing_provenance": 0, "results_imported": 0,
              "team_stat_rows_imported": 0, "unmapped_leagues": 0}
    db = Path(database_path)
    db.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db) as conn:
        conn.execute("PRAGMA foreign_keys=ON")
        for source_id, name, license_status, permitted in [
            ("open-matchday", "Open-Matchday", "RESTRICTED",
             "Private non-commercial research with attribution; underlying provider rights apply"),
            ("espn", "ESPN public site", "UNKNOWN",
             "Cross-check only; redistribution and model-use rights not verified"),
        ]:
            conn.execute("""INSERT OR IGNORE INTO source_registry
              (source_id,source_name,license_status,permitted_use,terms_url,reviewed_at_utc)
              VALUES (?,?,?,?,?,?)""",
              (source_id, name, license_status, permitted,
               "https://github.com/oladeeayo/open-matchday" if source_id=="open-matchday" else None,
               now.isoformat()))

        source_policies = {"open-matchday": "RESTRICTED", "espn": "UNKNOWN"}
        fixture_index = {}
        fixture_index_by_id = {}
        for row in fixtures:
            league = row.get("league")
            league_entry = LEAGUE_CODES.get(league)
            if not league_entry:
                counts["unmapped_leagues"] += 1
                continue
            league_id, country_code = league_entry
            try:
                kickoff = aware_utc(row.get("kickoff_utc"))
                captured = aware_utc(row.get("primary_retrieved_at_utc"))
            except ValueError:
                counts["observations_skipped_missing_provenance"] += 1
                continue
            source_id = str(row.get("primary_source") or "")
            sha = row.get("primary_snapshot_sha256")
            if source_id != "open-matchday" or not valid_sha(sha):
                counts["observations_skipped_missing_provenance"] += 1
                continue
            external_match_key = str(row.get("match_key") or "")
            home_name, away_name = row.get("home_team"), row.get("away_team")
            if not external_match_key or not home_name or not away_name:
                continue
            season_label = str(row.get("season_id") or season)
            season_id = f"{league_id}:{season_label}"
            # Older persisted normalized snapshots do not yet contain canonical IDs.
            # Recompute deterministically from explicit source-scoped aliases; if a
            # canonical ID is present, require an exact match rather than trusting it.
            home_id = str(row.get("home_team_id") or team_id(league_id, league, home_name, "Open-Matchday", alias_registry))
            away_id = str(row.get("away_team_id") or team_id(league_id, league, away_name, "Open-Matchday", alias_registry))
            computed_match_id = canonical_match_id(league_id, season_label, kickoff.isoformat(), home_id, away_id)
            provided_match_id = str(row.get("canonical_match_id") or "")
            if provided_match_id and provided_match_id != computed_match_id:
                raise ValueError(f"normalized canonical_match_id mismatch for external key {external_match_key}")
            match_id = provided_match_id or computed_match_id
            conn.execute("INSERT OR IGNORE INTO leagues VALUES (?,?,?,?)",
                         (league_id, league, country_code, now.isoformat()))
            conn.execute("INSERT OR IGNORE INTO seasons VALUES (?,?,?)",
                         (season_id, league_id, season))
            conn.execute("INSERT OR IGNORE INTO teams VALUES (?,?,?)",
                         (home_id, league_id, home_name))
            conn.execute("INSERT OR IGNORE INTO teams VALUES (?,?,?)",
                         (away_id, league_id, away_name))
            for canonical_id, team_name in ((home_id, home_name), (away_id, away_name)):
                approval = "APPROVED" if alias_is_explicit(league, "Open-Matchday", team_name, alias_registry) else "CANDIDATE"
                alias_id = digest_id("team-alias-v1", source_id, league_id, team_name)[:32]
                conn.execute("""INSERT OR IGNORE INTO team_aliases
                  (alias_id,team_id,source_name,source_team_name,approval_status,evidence_ref,created_at_utc)
                  VALUES (?,?,?,?,?,?,?)""",
                  (alias_id, canonical_id, "Open-Matchday", team_name, approval,
                   "team_alias_registry_v64.json" if approval == "APPROVED" else None,
                   now.isoformat()))
            conn.execute("""INSERT OR IGNORE INTO source_snapshots
              VALUES (?,?,?,?,?,?,?)""",
              (digest_id("snapshot-v1", source_id, sha)[:32], source_id,
               captured.isoformat(), None, sha, None, snapshot_freshness(captured, now)))
            conn.execute("""INSERT OR IGNORE INTO matches
              VALUES (?,?,?,?,?,?,?,?)""",
              (match_id, league_id, season_id, kickoff.isoformat(), home_id, away_id,
               row.get("match_status") or "UNKNOWN", now.isoformat()))
            existing = conn.execute(
                "SELECT league_id,kickoff_utc,home_team_id,away_team_id FROM matches WHERE match_id=?",
                (match_id,)).fetchone()
            if existing != (league_id, kickoff.isoformat(), home_id, away_id):
                raise ValueError(f"canonical match identity conflict for {match_id}")
            previous = fixture_index.get(external_match_key)
            if previous and previous["match_id"] != match_id:
                raise ValueError(f"external match key maps to multiple canonical fixtures: {external_match_key}")
            fixture_data = {"match_id": match_id, "league_id": league_id,
                             "home_id": home_id, "away_id": away_id, "event_at": kickoff.isoformat(), "source_id": source_id,
                             "snapshot_id": digest_id("snapshot-v1", source_id, sha)[:32],
                             "captured_at": captured.isoformat()}
            fixture_index[external_match_key] = fixture_data
            fixture_index_by_id[match_id] = fixture_data
            counts["fixtures_imported"] += 1

        result_values = {}
        evidence_metadata = {}
        team_values = {}
        for row in observations:
            external_match_key = row.get("match_key")
            fixture = fixture_index.get(external_match_key)
            source_id = str(row.get("source") or "")
            match_id = fixture["match_id"] if fixture else None
            sha = row.get("snapshot_sha256")
            try:
                captured = aware_utc(row.get("captured_at_utc") or row.get("observed_at_utc"))
                event_at = aware_utc(row.get("event_at_utc") or (fixture.get("event_at") if fixture else None))
            except ValueError:
                counts["observations_skipped_missing_provenance"] += 1
                continue
            # No synthetic or placeholder digest is created for source rows without a raw snapshot hash.
            if not fixture or source_id not in source_policies or not valid_sha(sha):
                counts["observations_skipped_missing_provenance"] += 1
                continue
            snapshot_id = digest_id("snapshot-v1", source_id, sha)[:32]
            conn.execute("""INSERT OR IGNORE INTO source_snapshots
              VALUES (?,?,?,?,?,?,?)""",
              (snapshot_id, source_id, captured.isoformat(), None, sha, None,
               snapshot_freshness(captured, now)))
            value = row.get("value")
            number = numeric(value)
            evidence = row.get("evidence_status") or ""
            # Legacy MATCHED labels are candidate-era evidence. Only the strict v2 token is eligible.
            data_status = "VERIFIED" if evidence == "STRICT_MATCHED_FRESH" else "UNVERIFIED"
            observation_id = digest_id("observation-v1", match_id, source_id,
                                       row.get("field"), snapshot_id, value)[:32]
            # Preserve only provider-native IDs here. A generated digest belongs in internal_row_id.
            source_record_id = row.get("source_record_id") or row.get("source_event_id") or None
            internal_row_id = row.get("internal_row_id") or ("row:" + digest_id("source-row-v1", source_id, sha, match_id, row.get("field"), value))
            conn.execute("""INSERT OR IGNORE INTO match_observations
              (observation_id,match_id,source_id,snapshot_id,field_name,numeric_value,text_value,
               event_at_utc,captured_at_utc,data_status,validation_status,license_status,
               source_record_id,source_url,internal_row_id)
              VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
              (observation_id, match_id, source_id, snapshot_id, row.get("field"),
               number, None if number is not None else (value or None),
               event_at.isoformat() if event_at else None, captured.isoformat(), data_status,
               row.get("validation_status") or evidence or "NORMALIZED_UNVERIFIED", source_policies[source_id],
               source_record_id, row.get("source_url") or None, internal_row_id))
            counts["observations_imported"] += 1
            key = (match_id, source_id, snapshot_id)
            result_values.setdefault(key, {})
            result_values[key][row.get("field")] = number
            meta = evidence_metadata.setdefault(key, {
                "source_record_ids": {}, "internal_row_ids": {}, "source_url": row.get("source_url") or None,
                "captured_at": captured.isoformat(), "event_at": event_at.isoformat() if event_at else None,
                "license_status": source_policies[source_id]})
            meta["source_record_ids"][row.get("field") or "unknown"] = source_record_id
            meta["internal_row_ids"][row.get("field") or "unknown"] = internal_row_id
            if not meta["source_url"] and row.get("source_url"):
                meta["source_url"] = row.get("source_url")
            if not meta["event_at"] and event_at:
                meta["event_at"] = event_at.isoformat()
            team_values.setdefault(key, {"home": {}, "away": {}, "source_record_ids": {"home": [], "away": []},
                                         "internal_row_ids": {"home": [], "away": []},
                                         "captured_at": captured.isoformat()})
            stat = TEAM_STATS.get(row.get("field"))
            if stat and number is not None:
                side, field = stat
                team_values[key][side][field] = number
                team_values[key]["source_record_ids"][side].append(source_record_id)
                team_values[key]["internal_row_ids"][side].append(internal_row_id)
                team_values[key]["captured_at"] = captured.isoformat()

        for (match_id, source_id, snapshot_id), values in result_values.items():
            home_goals, away_goals = values.get("home_goals"), values.get("away_goals")
            if home_goals is not None or away_goals is not None:
                meta = evidence_metadata[(match_id, source_id, snapshot_id)]
                half_home_goals = values.get("half_home_goals")
                half_away_goals = values.get("half_away_goals")
                score_fields = ("home_goals", "away_goals", "half_home_goals", "half_away_goals")
                score_present_fields = [field for field in score_fields if field in values]
                score_record_ids_by_field = [meta["source_record_ids"].get(field) for field in score_present_fields]
                score_record_ids = [record_id for record_id in score_record_ids_by_field if record_id]
                score_internal_row_ids = [meta["internal_row_ids"].get(field) for field in score_present_fields
                                          if meta["internal_row_ids"].get(field)]
                single_shared_provider_id = (
                    score_record_ids_by_field[0]
                    if score_record_ids_by_field and all(score_record_ids_by_field)
                    and len(set(score_record_ids_by_field)) == 1 else None
                )
                conn.execute("""INSERT OR IGNORE INTO match_results
                  (match_id,source_id,snapshot_id,home_goals,away_goals,half_home_goals,half_away_goals,
                   verification_status,source_record_id,source_url,event_at_utc,captured_at_utc,
                   license_status,validation_status,internal_row_id,source_record_ids_json)
                  VALUES (?,?,?,?,?,?,?,'UNVERIFIED',?,?,?,?,?,'UNVERIFIED',?,?)""",
                  (match_id, source_id, snapshot_id,
                   int(home_goals) if home_goals is not None and home_goals.is_integer() else None,
                   int(away_goals) if away_goals is not None and away_goals.is_integer() else None,
                   int(half_home_goals) if half_home_goals is not None and half_home_goals.is_integer() else None,
                   int(half_away_goals) if half_away_goals is not None and half_away_goals.is_integer() else None,
                   single_shared_provider_id,
                   meta["source_url"], meta["event_at"], meta["captured_at"], meta["license_status"],
                   "row:" + digest_id("match-result-row-v1", match_id, source_id, snapshot_id,
                       *sorted(score_internal_row_ids)),
                   json.dumps(sorted(set(score_record_ids)))))
                counts["results_imported"] += 1
            fixture = fixture_index_by_id[match_id]
            for side, team_key in (("home", "home_id"), ("away", "away_id")):
                fields = team_values[(match_id, source_id, snapshot_id)][side]
                if not fields:
                    continue
                stat_id = digest_id("team-stat-v1", match_id, source_id, snapshot_id, side)[:32]
                conn.execute("""INSERT OR IGNORE INTO team_statistics
                  (team_stat_id,match_id,team_id,source_id,snapshot_id,shots,shots_on_target,
                   fouls,corners,yellow_cards,red_cards,captured_at_utc,data_status,
                   validation_status,license_status,source_record_id,source_url,event_at_utc,internal_row_id,source_record_ids_json)
                  VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                  (stat_id, match_id, fixture[team_key], source_id, snapshot_id,
                   fields.get("shots"), fields.get("shots_on_target"), fields.get("fouls"),
                   fields.get("corners"), fields.get("yellow_cards"), fields.get("red_cards"),
                   evidence_metadata[(match_id, source_id, snapshot_id)]["captured_at"],
                   "UNVERIFIED", "NORMALIZED_SINGLE_SOURCE", source_policies[source_id],
                   (lambda ids: ids[0] if ids and all(ids) and len(set(ids)) == 1 else None)(
                       team_values[(match_id, source_id, snapshot_id)]["source_record_ids"][side]),
                   evidence_metadata[(match_id, source_id, snapshot_id)]["source_url"],
                   evidence_metadata[(match_id, source_id, snapshot_id)]["event_at"],
                   "row:" + digest_id("team-stat-row-v1", match_id, source_id, snapshot_id, side,
                       *sorted(team_values[(match_id, source_id, snapshot_id)]["internal_row_ids"][side])),
                   json.dumps(sorted(set(x for x in team_values[(match_id, source_id, snapshot_id)]["source_record_ids"][side] if x)))))
                counts["team_stat_rows_imported"] += 1

        conn.commit()
        integrity = conn.execute("PRAGMA integrity_check").fetchone()[0]
        if integrity != "ok":
            raise sqlite3.DatabaseError(integrity)
    return {**counts, "database": str(db), "integrity": integrity,
            "policy": "Open-Matchday rows retained as restricted/unverified evidence; no absent fields are imputed; rows without source SHA-256 or timezone-aware capture timestamps are skipped."}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--fixtures", default="normalized_data/normalized_fixtures.csv")
    parser.add_argument("--observations", default="normalized_data/normalized_observations.csv")
    parser.add_argument("--database", default="data/futbol_v64.sqlite")
    parser.add_argument("--season", default="2026/27")
    args = parser.parse_args()
    from v64_database import initialize_database
    initialize_database(args.database)
    result = import_normalized(args.fixtures, args.observations, args.database, args.season)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
