#!/usr/bin/env python3
"""Independent V26 TeamStrength Poisson engine reconstruction.

Implements the archived notebook's ridge-regularized xG Poisson objective.
All predictions use strictly earlier calendar dates; same-day rows are excluded.
This is a research engine and does not promote or replace Form/xG/Harman50.
"""
from __future__ import annotations

from datetime import date, datetime, timezone
import math
from typing import Iterable, Mapping

import numpy as np
from scipy.optimize import minimize
from scipy.stats import poisson


def _day(value) -> date:
    if isinstance(value, datetime):
        if value.tzinfo is not None:
            value = value.astimezone(timezone.utc)
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        raw = value.strip().replace("Z", "+00:00")
        try:
            parsed = datetime.fromisoformat(raw)
            if "T" in raw or " " in raw:
                if parsed.tzinfo is not None:
                    parsed = parsed.astimezone(timezone.utc)
                return parsed.date()
        except ValueError:
            pass
        return date.fromisoformat(value[:10])
    raise ValueError("date must be a date, datetime or ISO-8601 string")


def _is_missing_xg(value):
    if value is None:
        return True
    if isinstance(value, str) and not value.strip():
        return True
    try:
        return math.isnan(float(value))
    except (TypeError, ValueError):
        return False


def _finite_xg(value, field):
    if value is None or isinstance(value, bool):
        raise ValueError(f"{field} is missing")
    try:
        result = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{field} must be numeric") from exc
    if not math.isfinite(result) or result < 0:
        raise ValueError(f"{field} must be finite and non-negative")
    return result


def fit_league(rows: Iterable[Mapping], ridge: float = 2.0) -> dict:
    """Fit the archived league-level attack/defence Poisson regression.

    Required row fields: home, away, home_xg, away_xg. Rows must already
    be restricted to one league and a point-in-time-safe training window.
    """
    if isinstance(ridge, bool) or not isinstance(ridge, (int, float)) or not math.isfinite(ridge) or ridge < 0:
        raise ValueError("ridge must be a finite non-negative number")
    raw_data = list(rows)
    data = []
    excluded_missing_xg = 0
    for row in raw_data:
        if _is_missing_xg(row.get("home_xg")) or _is_missing_xg(row.get("away_xg")):
            excluded_missing_xg += 1
            continue
        data.append(row)
    if not data:
        raise ValueError("at least one historical match with complete home/away xG is required")
    teams = sorted({str(r["home"]) for r in data} | {str(r["away"]) for r in data})
    if len(teams) < 2:
        raise ValueError("at least two distinct teams are required")
    index = {team: i for i, team in enumerate(teams)}
    home_ix = np.asarray([index[str(r["home"])] for r in data], dtype=int)
    away_ix = np.asarray([index[str(r["away"])] for r in data], dtype=int)
    home_xg = np.asarray([_finite_xg(r.get("home_xg"), "home_xg") for r in data], dtype=float)
    away_xg = np.asarray([_finite_xg(r.get("away_xg"), "away_xg") for r in data], dtype=float)
    n_teams = len(teams)

    def objective(theta):
        bh, ba = theta[:2]
        attack = theta[2:2+n_teams]
        defence = theta[2+n_teams:]
        eta_home = np.clip(bh + attack[home_ix] - defence[away_ix], -4, 2.5)
        eta_away = np.clip(ba + attack[away_ix] - defence[home_ix], -4, 2.5)
        loss = np.sum(np.exp(eta_home) - home_xg * eta_home)
        loss += np.sum(np.exp(eta_away) - away_xg * eta_away)
        loss += float(ridge) * (np.sum(attack**2) + np.sum(defence**2))
        loss += 100.0 * (attack.mean()**2 + defence.mean()**2)
        return float(loss)

    initial = np.zeros(2 + 2*n_teams, dtype=float)
    initial[0] = math.log(max(float(home_xg.mean()), 0.05))
    initial[1] = math.log(max(float(away_xg.mean()), 0.05))
    result = minimize(objective, initial, method="L-BFGS-B", options={"maxiter": 3000})
    if not result.success or not math.isfinite(float(result.fun)) or not np.all(np.isfinite(result.x)):
        raise RuntimeError(f"V26 ridge optimizer failed: {result.message}")
    theta = result.x
    return {
        "teams": teams, "index": index, "bh": float(theta[0]), "ba": float(theta[1]),
        "attack": {team: float(theta[2+i]) for i, team in enumerate(teams)},
        "defence": {team: float(theta[2+n_teams+i]) for i, team in enumerate(teams)},
        "matches": len(data), "excluded_missing_xg": excluded_missing_xg, "ridge": float(ridge), "objective": float(result.fun),
        "optimizer_success": bool(result.success), "optimizer_message": str(result.message),
    }


def score_distribution(lambda_home: float, lambda_away: float, max_goals: int = 30) -> dict:
    """Independent Poisson grid, with tail mass folded into the final row/column."""
    for value, name in ((lambda_home, "lambda_home"), (lambda_away, "lambda_away")):
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value <= 0:
            raise ValueError(f"{name} must be finite and positive")
    if isinstance(max_goals, bool) or not isinstance(max_goals, int) or max_goals < 5:
        raise ValueError("max_goals must be an integer >= 5")
    goals = np.arange(max_goals + 1)
    p_home_goals = poisson.pmf(goals, lambda_home)
    p_away_goals = poisson.pmf(goals, lambda_away)
    p_home_goals[-1] += max(0.0, 1.0 - float(p_home_goals.sum()))
    p_away_goals[-1] += max(0.0, 1.0 - float(p_away_goals.sum()))
    matrix = np.outer(p_home_goals, p_away_goals)
    p1 = float(np.tril(matrix, -1).sum())
    px = float(np.trace(matrix))
    p2 = float(np.triu(matrix, 1).sum())
    total = p1 + px + p2
    probs = np.asarray([p1, px, p2], dtype=float) / total
    ranked_indices = np.argsort(matrix.ravel())[::-1][:5]
    top_scores = []
    for flat_index in ranked_indices:
        h, a = np.unravel_index(int(flat_index), matrix.shape)
        top_scores.append({"score": f"{h}-{a}", "probability": float(matrix[h, a])})
    return {
        "matrix": matrix.tolist(), "matrix_probability_sum": float(matrix.sum()),
        "1x2_raw": {"home": float(probs[0]), "draw": float(probs[1]), "away": float(probs[2])},
        "most_likely_score": top_scores[0]["score"], "top_scores": top_scores,
    }


def calibrate_1x2(probabilities: Mapping, temperature: float = 0.91) -> dict:
    if isinstance(temperature, bool) or not isinstance(temperature, (int, float)) or not math.isfinite(temperature) or temperature <= 0:
        raise ValueError("temperature must be finite and positive")
    values = np.asarray([probabilities["home"], probabilities["draw"], probabilities["away"]], dtype=float)
    if np.any(~np.isfinite(values)) or np.any(values <= 0) or not math.isclose(float(values.sum()), 1.0, rel_tol=0, abs_tol=1e-8):
        raise ValueError("1X2 probabilities must be positive, finite and sum to one")
    logits = np.log(np.clip(values, 1e-12, 1.0)) / float(temperature)
    logits -= logits.max()
    calibrated = np.exp(logits)
    calibrated /= calibrated.sum()
    return {"home": float(calibrated[0]), "draw": float(calibrated[1]), "away": float(calibrated[2])}


def predict_fixture(history: Iterable[Mapping], league: str, home: str, away: str,
                    kickoff_utc, min_matches: int = 2, eligibility: str = "target_venue",
                    ridge: float = 2.0, temperature: float = 0.91, max_goals: int = 30):
    """Fit from strictly earlier same-league matches and predict one fixture.

    target_venue eligibility (V26 archive): home team needs min_matches prior
    home matches; away team needs min_matches prior away matches.
    both_venues eligibility (V27 strict test): each team needs min_matches
    prior home and min_matches prior away matches.
    """
    if isinstance(min_matches, bool) or not isinstance(min_matches, int) or min_matches < 1:
        raise ValueError("min_matches must be a positive integer")
    if eligibility not in ("target_venue", "both_venues"):
        raise ValueError("eligibility must be target_venue or both_venues")
    target_day = _day(kickoff_utc)
    prior = []
    for row in history:
        if str(row.get("league")) != str(league):
            continue
        if _day(row["date"]) < target_day:
            prior.append(dict(row))
    trainable_prior = [r for r in prior if not _is_missing_xg(r.get("home_xg")) and not _is_missing_xg(r.get("away_xg"))]
    home_prior_home = sum(1 for r in trainable_prior if str(r["home"]) == str(home))
    home_prior_away = sum(1 for r in trainable_prior if str(r["away"]) == str(home))
    away_prior_home = sum(1 for r in trainable_prior if str(r["home"]) == str(away))
    away_prior_away = sum(1 for r in trainable_prior if str(r["away"]) == str(away))
    if eligibility == "target_venue":
        eligible = home_prior_home >= min_matches and away_prior_away >= min_matches
    else:
        eligible = (home_prior_home >= min_matches and home_prior_away >= min_matches
                    and away_prior_home >= min_matches and away_prior_away >= min_matches)
    if not eligible:
        return None
    model = fit_league(trainable_prior, ridge=ridge)
    if str(home) not in model["index"] or str(away) not in model["index"]:
        return None
    lambda_home = math.exp(model["bh"] + model["attack"][str(home)] - model["defence"][str(away)])
    lambda_away = math.exp(model["ba"] + model["attack"][str(away)] - model["defence"][str(home)])
    score = score_distribution(lambda_home, lambda_away, max_goals=max_goals)
    calibrated = calibrate_1x2(score["1x2_raw"], temperature=temperature)
    return {
        "league": str(league), "kickoff_date_utc": target_day.isoformat(),
        "home": str(home), "away": str(away), "lambda_home": lambda_home,
        "lambda_away": lambda_away, "1x2_raw": score["1x2_raw"],
        "1x2_calibrated": calibrated, "most_likely_score": score["most_likely_score"],
        "top_scores": score["top_scores"], "history_matches": model["matches"],
        "excluded_missing_xg_history_rows": len(prior) - len(trainable_prior) + model["excluded_missing_xg"],
        "home_prior_home_matches": home_prior_home, "home_prior_away_matches": home_prior_away,
        "away_prior_home_matches": away_prior_home, "away_prior_away_matches": away_prior_away,
        "eligibility": eligibility, "ridge": float(ridge), "temperature": float(temperature),
        "fit_cutoff_exclusive_utc_date": target_day.isoformat(),
        "model_status": "RESEARCH_ONLY_NOT_PROMOTED",
    }