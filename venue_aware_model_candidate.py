#!/usr/bin/env python3
"""Venue-aware Form/xG challenger.

This is an isolated challenger implementation. It does not replace or mutate
offline_model_engine.py, baseline weights, historical predictions or locks.
Only strictly prior rows are eligible when before_date is supplied.
"""
from __future__ import annotations
from datetime import date, datetime
import math

from offline_model_engine import normalize_name, parse_day, summarize


def _team_venue_rows(rows, league, team, venue, before_date=None):
    if venue not in ("home", "away"):
        raise ValueError("venue must be home or away")
    target = parse_day(before_date) if before_date is not None else None
    key = normalize_name(team)
    selected = []
    for row in rows:
        if row.get("league") != league:
            continue
        if target is not None and parse_day(row["date"]) >= target:
            continue
        home_key = row.get("home_key", normalize_name(row["home"]))
        away_key = row.get("away_key", normalize_name(row["away"]))
        if venue == "home" and home_key == key:
            selected.append(row)
        elif venue == "away" and away_key == key:
            selected.append(row)
    return sorted(selected, key=lambda r: parse_day(r["date"]))


def _rates(rows, venue, kind):
    attack, conceded = [], []
    for row in rows:
        if kind == "form":
            if venue == "home":
                scored, against = row.get("hg"), row.get("ag")
            else:
                scored, against = row.get("ag"), row.get("hg")
        elif kind == "xg":
            if venue == "home":
                scored, against = row.get("hxg"), row.get("axg")
            else:
                scored, against = row.get("axg"), row.get("hxg")
        else:
            raise ValueError("kind must be form or xg")
        if scored is None or against is None:
            continue
        try:
            scored, against = float(scored), float(against)
        except (TypeError, ValueError):
            continue
        if not all(math.isfinite(x) and x >= 0 for x in (scored, against)):
            continue
        attack.append(scored)
        conceded.append(against)
    if not attack:
        return None
    return sum(attack) / len(attack), sum(conceded) / len(conceded), len(attack)


def _league_venue_baseline(rows, league, venue, kind, before_date=None):
    target = parse_day(before_date) if before_date is not None else None
    vals = []
    for row in rows:
        if row.get("league") != league:
            continue
        if target is not None and parse_day(row["date"]) >= target:
            continue
        if kind == "form":
            value = row.get("hg") if venue == "home" else row.get("ag")
        elif kind == "xg":
            value = row.get("hxg") if venue == "home" else row.get("axg")
        else:
            raise ValueError("kind must be form or xg")
        if value is None:
            continue
        try:
            value = float(value)
        except (TypeError, ValueError):
            continue
        if math.isfinite(value) and value >= 0:
            vals.append(value)
    return sum(vals) / len(vals) if vals else None


def predict_venue_aware(history, league, home, away, kind, before_date=None, min_history=3):
    """Return a venue-aware score distribution or None when any required rate is missing."""
    if isinstance(min_history, bool) or not isinstance(min_history, int) or min_history < 1:
        raise ValueError("min_history must be a positive integer")
    home_rows = _team_venue_rows(history, league, home, "home", before_date)
    away_rows = _team_venue_rows(history, league, away, "away", before_date)
    home_rates = _rates(home_rows, "home", kind)
    away_rates = _rates(away_rows, "away", kind)
    if not home_rates or not away_rates:
        return None
    if home_rates[2] < min_history or away_rates[2] < min_history:
        return None
    home_base = _league_venue_baseline(history, league, "home", kind, before_date)
    away_base = _league_venue_baseline(history, league, "away", kind, before_date)
    if home_base is None or away_base is None or home_base <= 0 or away_base <= 0:
        return None
    lambda_home = home_rates[0] * away_rates[1] / home_base
    lambda_away = away_rates[0] * home_rates[1] / away_base
    if not all(math.isfinite(x) and x >= 0 for x in (lambda_home, lambda_away)):
        return None
    result = summarize(lambda_home, lambda_away)
    result.update({
        "model_variant": "venue-aware-challenger-v1",
        "kind": kind,
        "home_venue_matches": home_rates[2],
        "away_venue_matches": away_rates[2],
        "league_home_baseline": round(home_base, 6),
        "league_away_baseline": round(away_base, 6),
        "before_date_exclusive": parse_day(before_date).isoformat() if before_date is not None else None,
        "promotion_status": "NOT_EVALUATED",
    })
    return result
