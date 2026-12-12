#!/usr/bin/env python3
"""Stable, direction-preserving canonical match identifiers."""
from __future__ import annotations
import hashlib
import json
import unicodedata
from datetime import datetime, timezone


def _required_id(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty canonical identifier")
    return unicodedata.normalize("NFKC", value.strip()).casefold()


def parse_aware_datetime(value, field="kickoff_utc"):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be an ISO-8601 timestamp with timezone")
    try:
        parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"{field} is not valid ISO-8601") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(f"{field} must include an explicit UTC offset")
    return parsed.astimezone(timezone.utc)


def canonical_match_payload(league_id, season_id, kickoff_utc, home_team_id, away_team_id):
    league = _required_id(league_id, "league_id")
    season = _required_id(season_id, "season_id")
    home = _required_id(home_team_id, "home_team_id")
    away = _required_id(away_team_id, "away_team_id")
    if home == away:
        raise ValueError("home_team_id and away_team_id must be different")
    kickoff = parse_aware_datetime(kickoff_utc).isoformat(timespec="auto").replace("+00:00", "Z")
    return {
        "schema": "canonical-match-id-v1",
        "league_id": league,
        "season_id": season,
        "kickoff_utc": kickoff,
        "home_team_id": home,
        "away_team_id": away,
    }


def canonical_match_id(league_id, season_id, kickoff_utc, home_team_id, away_team_id):
    payload = canonical_match_payload(league_id, season_id, kickoff_utc, home_team_id, away_team_id)
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return "match_" + hashlib.sha256(encoded).hexdigest()
