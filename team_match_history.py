#!/usr/bin/env python3
"""Leakage-safe team match history from normalized fixtures and long observations.

Only completed prior matches with both goals from one source/snapshot and a
timezone-aware capture timestamp no later than the prediction cutoff are used.
Open-Matchday evidence remains restricted/research-only until license clearance.
"""
from __future__ import annotations
from datetime import datetime, timezone


def parse_utc(value, field="timestamp"):
    if not value:
        raise ValueError(f"{field} missing")
    try:
        dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{field} must be ISO-8601") from exc
    if dt.tzinfo is None or dt.utcoffset() is None:
        raise ValueError(f"{field} must include an explicit timezone")
    return dt.astimezone(timezone.utc)


def _truthy(value):
    return str(value or "").strip().casefold() in {"true", "1", "yes"}


def _score_history(fixtures, observations, cutoff, league):
    fixture_map = {str(row.get("match_key")): row for row in fixtures}
    grouped = {}
    for row in observations:
        if row.get("source") != "open-matchday":
            continue
        if row.get("evidence_status") != "COMPLETED_MATCH_STAT":
            continue
        key = str(row.get("match_key") or "")
        fixture = fixture_map.get(key)
        if not fixture or fixture.get("league") != league or not _truthy(fixture.get("is_completed")):
            continue
        try:
            captured = parse_utc(row.get("observed_at_utc"), "observed_at_utc")
            kickoff = parse_utc(fixture.get("kickoff_utc"), "kickoff_utc")
        except ValueError:
            continue
        # A completed flag is not sufficient: the event itself must have ended
        # before the prediction cutoff, in addition to its result being captured.
        if kickoff >= cutoff or captured > cutoff:
            continue
        snapshot = str(row.get("snapshot_sha256") or "")
        if len(snapshot) != 64:
            continue
        group_key = (key, snapshot)
        record = grouped.setdefault(group_key, {
            "fixture": fixture, "captured_at": captured, "snapshot_sha256": snapshot,
            "values": {}, "source": "open-matchday", "license_status": "RESTRICTED"
        })
        if captured > record["captured_at"]:
            record["captured_at"] = captured
        field = str(row.get("field") or "")
        if field in {"home_goals", "away_goals"}:
            value = str(row.get("value") or "").strip()
            if not value:
                continue
            try:
                goals = int(value)
            except ValueError:
                continue
            if goals < 0:
                continue
            record["values"][field] = goals

    by_match = {}
    for record in grouped.values():
        if not {"home_goals", "away_goals"}.issubset(record["values"]):
            continue
        key = str(record["fixture"].get("match_key"))
        previous = by_match.get(key)
        if previous is None or record["captured_at"] > previous["captured_at"]:
            by_match[key] = record

    history = []
    for record in by_match.values():
        fixture = record["fixture"]
        kickoff = parse_utc(fixture["kickoff_utc"], "kickoff_utc")
        history.append({
            "match_key": str(fixture["match_key"]),
            "kickoff": kickoff,
            "home_team": str(fixture["home_team"]),
            "away_team": str(fixture["away_team"]),
            "home_goals": record["values"]["home_goals"],
            "away_goals": record["values"]["away_goals"],
            "captured_at": record["captured_at"],
            "snapshot_sha256": record["snapshot_sha256"],
            "license_status": record["license_status"],
        })
    return history


def _summary(matches, team, venue=None, window=5):
    selected = [
        match for match in matches
        if (match["home_team"] == team or match["away_team"] == team)
        and (venue is None or (venue == "home" and match["home_team"] == team)
             or (venue == "away" and match["away_team"] == team))
    ][:window]
    if len(selected) < window:
        return {"sample_count": len(selected), "complete": False,
                "goals_for_avg": None, "goals_against_avg": None}
    gf = ga = 0
    for match in selected:
        if match["home_team"] == team:
            gf += match["home_goals"]; ga += match["away_goals"]
        else:
            gf += match["away_goals"]; ga += match["home_goals"]
    return {"sample_count": len(selected), "complete": True,
            "goals_for_avg": gf / window, "goals_against_avg": ga / window}


def build_team_history_features(target_fixture, fixtures, observations, prediction_cutoff_utc):
    cutoff = parse_utc(prediction_cutoff_utc, "prediction_cutoff_utc")
    kickoff = parse_utc(target_fixture.get("kickoff_utc"), "target kickoff_utc")
    if cutoff >= kickoff:
        raise ValueError("prediction cutoff must be before target kickoff")
    league = str(target_fixture.get("league") or "")
    if not league:
        raise ValueError("target league missing")
    history = _score_history(fixtures, observations, cutoff, league)
    history = [m for m in history if m["kickoff"] < kickoff]
    history.sort(key=lambda m: (m["kickoff"], m["match_key"]), reverse=True)

    home_team = str(target_fixture.get("home_team") or "")
    away_team = str(target_fixture.get("away_team") or "")
    if not home_team or not away_team or home_team == away_team:
        raise ValueError("target fixture requires distinct home and away teams")

    def team_block(team, target_venue):
        team_matches = [m for m in history if team in (m["home_team"], m["away_team"])]
        home_matches = [m for m in team_matches if m["home_team"] == team]
        away_matches = [m for m in team_matches if m["away_team"] == team]
        latest = team_matches[0] if team_matches else None
        rest_days = ((kickoff - latest["kickoff"]).total_seconds() / 86400) if latest else None
        return {
            "team": team,
            "last5": _summary(team_matches, team, window=5),
            "last10": _summary(team_matches, team, window=10),
            "home_last5": _summary(home_matches, team, venue="home", window=5),
            "away_last5": _summary(away_matches, team, venue="away", window=5),
            "home_last10": _summary(home_matches, team, venue="home", window=10),
            "away_last10": _summary(away_matches, team, venue="away", window=10),
            "rest_days": rest_days,
            "prior_match_count": len(team_matches),
            "latest_prior_match_utc": latest["kickoff"].isoformat().replace("+00:00", "Z") if latest else None,
        }

    max_capture = max((m["captured_at"] for m in history), default=None)
    return {
        "schema": "v64-team-match-history-v1",
        "match_key": target_fixture.get("match_key"),
        "league": league,
        "kickoff_utc": kickoff.isoformat().replace("+00:00", "Z"),
        "prediction_cutoff_utc": cutoff.isoformat().replace("+00:00", "Z"),
        "home": team_block(home_team, "home"),
        "away": team_block(away_team, "away"),
        "source": "open-matchday",
        "source_capture_max_utc": max_capture.isoformat().replace("+00:00", "Z") if max_capture else None,
        "license_status": "RESTRICTED" if history else "UNKNOWN",
        "eligibility_status": "RESEARCH_ONLY_RESTRICTED_SOURCE" if history else "UNKNOWN_NO_ELIGIBLE_HISTORY",
        "model_eligible": False,
        "policy": "Only completed prior matches captured by prediction cutoff are included; insufficient windows and missing values remain null. Open-Matchday license status prevents production model use without permission.",
    }


def build_normalized_result_rows(fixtures, observations, alias_registry, prediction_cutoff_utc):
    """Convert timestamped Open-Matchday score evidence into offline-engine rows.

    Team identities must resolve through the explicit Open-Matchday alias registry.
    xG remains NULL because this input path contains completed score observations only.
    """
    cutoff = parse_utc(prediction_cutoff_utc, "prediction_cutoff_utc")
    aliases_root = alias_registry.get("aliases", {})
    rows = []
    unresolved_aliases = []
    leagues = sorted({str(row.get("league") or "") for row in fixtures if row.get("league")})
    for league in leagues:
        source_aliases = aliases_root.get(league, {}).get("Open-Matchday", {})
        for match in _score_history(fixtures, observations, cutoff, league):
            home = match["home_team"]
            away = match["away_team"]
            home_key = source_aliases.get(home)
            away_key = source_aliases.get(away)
            if not home_key or not away_key:
                unresolved_aliases.append({
                    "league": league, "match_key": match["match_key"],
                    "home": home, "away": away,
                    "home_resolved": bool(home_key), "away_resolved": bool(away_key)
                })
                continue
            rows.append({
                "league": league,
                "date": match["kickoff"].date(),
                "kickoff_utc": match["kickoff"].isoformat().replace("+00:00", "Z"),
                "home": home,
                "away": away,
                "home_key": home_key,
                "away_key": away_key,
                "hg": match["home_goals"],
                "ag": match["away_goals"],
                "hxg": None,
                "axg": None,
                "source": "open-matchday",
                "source_capture_at_utc": match["captured_at"].isoformat().replace("+00:00", "Z"),
                "source_snapshot_sha256": match["snapshot_sha256"],
                "license_status": match["license_status"],
                "match_key": match["match_key"],
            })
    rows.sort(key=lambda row: (row["date"], row["league"], row["home_key"], row["away_key"]))
    return rows, unresolved_aliases


def assess_league_result_freshness(fixtures, history_rows, prediction_cutoff_utc,
                                   max_latest_result_age_hours=72,
                                   overdue_grace_hours=6,
                                   unresolved_lookback_hours=72):
    """Fail closed when the league result feed is stale or recent past fixtures remain unresolved."""
    from datetime import timedelta
    cutoff = parse_utc(prediction_cutoff_utc, "prediction_cutoff_utc")
    leagues = sorted({str(row.get("league") or "") for row in fixtures if row.get("league")})
    result = {}
    for league in leagues:
        league_history = [row for row in history_rows if row.get("league") == league]
        latest_dt = max((parse_utc(row["kickoff_utc"], "kickoff_utc")
                          for row in league_history if row.get("kickoff_utc")), default=None)
        latest_kickoff = latest_dt.date() if latest_dt else None
        latest_age = ((cutoff - latest_dt).total_seconds() / 3600) if latest_dt else None
        verified_keys = {str(row.get("match_key")) for row in league_history}
        unresolved = []
        for fixture in fixtures:
            if fixture.get("league") != league:
                continue
            status = str(fixture.get("match_status") or "").upper()
            if status in {"CANCELLED", "POSTPONED", "ABANDONED"}:
                continue
            try:
                kickoff = parse_utc(fixture.get("kickoff_utc"), "kickoff_utc")
            except ValueError:
                unresolved.append({
                    "match_key": fixture.get("match_key"),
                    "kickoff_utc": fixture.get("kickoff_utc"),
                    "home_team": fixture.get("home_team"),
                    "away_team": fixture.get("away_team"),
                    "age_hours": None,
                    "status": status or "UNKNOWN",
                    "reason": "INVALID_OR_TIMEZONE_NAIVE_KICKOFF",
                })
                continue
            age_hours = (cutoff - kickoff).total_seconds() / 3600
            if not (overdue_grace_hours < age_hours <= unresolved_lookback_hours):
                continue
            completed = _truthy(fixture.get("is_completed")) or status == "COMPLETED"
            match_key = str(fixture.get("match_key") or "")
            if completed and match_key in verified_keys:
                continue
            unresolved.append({
                "match_key": fixture.get("match_key"),
                "kickoff_utc": kickoff.isoformat().replace("+00:00", "Z"),
                "home_team": fixture.get("home_team"),
                "away_team": fixture.get("away_team"),
                "age_hours": round(age_hours, 2),
                "status": status or "UNKNOWN",
                "reason": "COMPLETED_WITHOUT_VERIFIED_SCORE" if completed else "OVERDUE_UNRESOLVED_FIXTURE",
            })
        reasons = []
        if latest_age is None:
            reasons.append("NO_VERIFIED_RESULT_HISTORY")
        elif latest_age > max_latest_result_age_hours:
            reasons.append("LATEST_RESULT_STALE")
        if unresolved:
            reasons.append("OVERDUE_UNRESOLVED_FIXTURES")
        result[league] = {
            "status": "FRESH" if not reasons else "INELIGIBLE",
            "eligible": not reasons,
            "latest_result_date": latest_kickoff.isoformat() if latest_kickoff else None,
            "latest_result_age_hours": round(latest_age, 2) if latest_age is not None else None,
            "max_latest_result_age_hours": max_latest_result_age_hours,
            "overdue_unresolved_fixture_count": len(unresolved),
            "overdue_unresolved_fixtures": unresolved,
            "reasons": reasons,
        }
    return result
