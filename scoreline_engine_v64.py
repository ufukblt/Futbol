#!/usr/bin/env python3
"""V64 scoreline distribution challenger; independent from the existing baseline engine.

Implements independent Poisson, Dixon-Coles low-score adjustment and bivariate
Poisson with an explicit shared component. No parameters are fitted here.
"""
from __future__ import annotations
import math


def _validate_rate(value, name):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
        raise ValueError(f"{name} must be a finite non-negative number")
    return float(value)


def poisson_pmf(rate, goals):
    rate = _validate_rate(rate, "rate")
    if isinstance(goals, bool) or not isinstance(goals, int) or goals < 0:
        raise ValueError("goals must be a non-negative integer")
    if rate == 0:
        return 1.0 if goals == 0 else 0.0
    return math.exp(-rate + goals * math.log(rate) - math.lgamma(goals + 1))


def _independent_matrix(home_rate, away_rate, max_goals):
    return [[poisson_pmf(home_rate, h) * poisson_pmf(away_rate, a)
             for a in range(max_goals + 1)] for h in range(max_goals + 1)]


def _dixon_coles_matrix(home_rate, away_rate, rho, max_goals):
    if isinstance(rho, bool) or not isinstance(rho, (int, float)) or not math.isfinite(rho):
        raise ValueError("rho must be finite")
    matrix = _independent_matrix(home_rate, away_rate, max_goals)
    factors = {
        (0, 0): 1 - home_rate * away_rate * rho,
        (0, 1): 1 + home_rate * rho,
        (1, 0): 1 + away_rate * rho,
        (1, 1): 1 - rho,
    }
    if any(v < 0 for v in factors.values()):
        raise ValueError("rho produces a negative Dixon-Coles low-score probability")
    for (h, a), factor in factors.items():
        if h <= max_goals and a <= max_goals:
            matrix[h][a] *= factor
    return matrix


def _bivariate_matrix(home_rate, away_rate, shared_rate, max_goals):
    shared_rate = _validate_rate(shared_rate, "shared_rate")
    if shared_rate >= min(home_rate, away_rate) and shared_rate != 0:
        raise ValueError("shared_rate must be smaller than both marginal goal rates")
    home_private = home_rate - shared_rate
    away_private = away_rate - shared_rate
    matrix = []
    for h in range(max_goals + 1):
        row = []
        for a in range(max_goals + 1):
            probability = 0.0
            for common in range(min(h, a) + 1):
                probability += (poisson_pmf(home_private, h-common)
                                * poisson_pmf(away_private, a-common)
                                * poisson_pmf(shared_rate, common))
            row.append(probability)
        matrix.append(row)
    return matrix


def _normalize(matrix):
    total = sum(sum(row) for row in matrix)
    if not math.isfinite(total) or total <= 0:
        raise ValueError("score probability matrix has no finite mass")
    return [[p / total for p in row] for row in matrix]


def scoreline_distribution(home_lambda, away_lambda, method="poisson",
                           max_goals=12, rho=0.0, shared_rate=0.0):
    home_rate = _validate_rate(home_lambda, "home_lambda")
    away_rate = _validate_rate(away_lambda, "away_lambda")
    if home_rate == 0 or away_rate == 0:
        # Zero marginal means are mathematically valid for Poisson but bivariate
        # shared component must remain zero.
        if shared_rate:
            raise ValueError("shared_rate must be zero when either marginal rate is zero")
    if isinstance(max_goals, bool) or not isinstance(max_goals, int) or max_goals < 5:
        raise ValueError("max_goals must be an integer >= 5")
    if method == "poisson":
        raw = _independent_matrix(home_rate, away_rate, max_goals)
    elif method == "dixon_coles":
        raw = _dixon_coles_matrix(home_rate, away_rate, rho, max_goals)
    elif method == "bivariate_poisson":
        raw = _bivariate_matrix(home_rate, away_rate, shared_rate, max_goals)
    else:
        raise ValueError("method must be poisson, dixon_coles or bivariate_poisson")
    matrix = _normalize(raw)
    cells = [(h, a, matrix[h][a]) for h in range(max_goals+1) for a in range(max_goals+1)]
    ranked = sorted(cells, key=lambda x: (-x[2], x[0], x[1]))
    home_win = sum(p for h, a, p in cells if h > a)
    draw = sum(p for h, a, p in cells if h == a)
    away_win = sum(p for h, a, p in cells if h < a)
    total_goals = [sum(matrix[h][a] for h in range(max_goals+1)
                       for a in range(max_goals+1) if h+a == total)
                   for total in range(2*max_goals+1)]
    top3 = ranked[:3]
    top5 = ranked[:5]
    return {
        "method": method,
        "lambda_home": home_rate,
        "lambda_away": away_rate,
        "matrix_max_goals": max_goals,
        "matrix_probability_sum": sum(sum(row) for row in matrix),
        "score_matrix": matrix,
        "most_likely_score": {"score": f"{ranked[0][0]}-{ranked[0][1]}", "probability": ranked[0][2]},
        "top3_scores": [{"score": f"{h}-{a}", "probability": p} for h,a,p in top3],
        "top3_probability_sum": sum(x[2] for x in top3),
        "top5_scores": [{"score": f"{h}-{a}", "probability": p} for h,a,p in top5],
        "top5_probability_sum": sum(x[2] for x in top5),
        "1x2": {"home": home_win, "draw": draw, "away": away_win},
        "over_2_5": sum(p for h,a,p in cells if h+a >= 3),
        "under_2_5": sum(p for h,a,p in cells if h+a <= 2),
        "both_teams_to_score": sum(p for h,a,p in cells if h > 0 and a > 0),
        "total_goals_distribution": total_goals,
        "goal_difference_distribution": {
            str(d): sum(p for h,a,p in cells if h-a == d)
            for d in range(-max_goals, max_goals+1)
        },
        "calibration_status": "NOT_ESTABLISHED",
        "confidence_label": "NOT_ASSIGNED"
    }


def scoreline_metrics(prediction, actual_home, actual_away):
    """Return per-match metrics; no fitted calibration or confidence claims."""
    if (isinstance(actual_home, bool) or isinstance(actual_away, bool)
        or not isinstance(actual_home, int) or not isinstance(actual_away, int)
        or actual_home < 0 or actual_away < 0):
        raise ValueError("actual goals must be non-negative integers")
    matrix = prediction["score_matrix"]
    h, a = actual_home, actual_away
    exact_probability = matrix[h][a] if h < len(matrix) and a < len(matrix) else 0.0
    ranked = prediction["top5_scores"]
    actual = f"{h}-{a}"
    top3 = {x["score"] for x in prediction["top3_scores"]}
    top5 = {x["score"] for x in ranked}
    score = prediction["most_likely_score"]["score"]
    ph = prediction["1x2"]["home"]
    pd = prediction["1x2"]["draw"]
    pa = prediction["1x2"]["away"]
    actual_outcome = 0 if h > a else (1 if h == a else 2)
    probabilities = (ph, pd, pa)
    return {
        "exact_score_hit": score == actual,
        "top3_score_hit": actual in top3,
        "top5_score_hit": actual in top5,
        "scoreline_negative_log_likelihood": -math.log(max(exact_probability, 1e-15)),
        "1x2_brier": sum((p - (1.0 if i == actual_outcome else 0.0))**2
                         for i,p in enumerate(probabilities)),
        "1x2_log_loss": -math.log(max(probabilities[actual_outcome], 1e-15)),
        "home_goal_absolute_error": abs(prediction["lambda_home"] - h),
        "away_goal_absolute_error": abs(prediction["lambda_away"] - a),
        "total_goal_absolute_error": abs(prediction["lambda_home"] + prediction["lambda_away"] - h - a),
        "within_one_goal": abs(int(score.split("-")[0])-h) <= 1
                           and abs(int(score.split("-")[1])-a) <= 1
    }
