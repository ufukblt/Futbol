"""Faithful Python port of The Open Model's public Dixon-Coles score engine.

Experimental reproduction only. Requires team Elo ratings available strictly
before the target kickoff. Never feed current ratings into historical matches.
"""
from __future__ import annotations

import math

DC_RHO = -0.13
HOME_ADV_CLUB = 65.0


def expected_goals(rating: float, opponent: float, home_bonus: float = 0.0) -> float:
    value = 1.35 + ((rating + home_bonus) - opponent) / 400.0
    return max(0.3, min(3.5, value))


def poisson_pmf(k: int, lam: float) -> float:
    if k < 0 or int(k) != k:
        raise ValueError("goal count must be a non-negative integer")
    if lam <= 0:
        return 1.0 if k == 0 else 0.0
    p = math.exp(-lam)
    for i in range(1, int(k) + 1):
        p *= lam / i
    return p


def dc_tau(home_goals: int, away_goals: int, lam: float, mu: float, rho: float = DC_RHO) -> float:
    if home_goals == 0 and away_goals == 0:
        return 1.0 - lam * mu * rho
    if home_goals == 0 and away_goals == 1:
        return 1.0 + lam * rho
    if home_goals == 1 and away_goals == 0:
        return 1.0 + mu * rho
    if home_goals == 1 and away_goals == 1:
        return 1.0 - rho
    return 1.0


def score_grid(elo_home: float, elo_away: float, home_adv: float = HOME_ADV_CLUB) -> dict:
    lam = expected_goals(elo_home, elo_away, home_adv)
    mu = expected_goals(elo_away, elo_home, -home_adv / 2.0)
    raw = []
    total = 0.0
    for h in range(9):
        row = []
        for a in range(9):
            p = poisson_pmf(h, lam) * poisson_pmf(a, mu) * dc_tau(h, a, lam, mu)
            row.append(p)
            total += p
        raw.append(row)

    grid = [[0.0 for _ in range(6)] for _ in range(6)]
    for h in range(9):
        for a in range(9):
            grid[min(h, 5)][min(a, 5)] += raw[h][a] / total

    top = [
        {
            "home_goals": h,
            "away_goals": a,
            "home_goals_label": "5+" if h == 5 else str(h),
            "away_goals_label": "5+" if a == 5 else str(a),
            "bucketed_not_exact": h == 5 or a == 5,
            "probability": grid[h][a],
        }
        for h in range(6) for a in range(6)
    ]
    top.sort(key=lambda item: item["probability"], reverse=True)
    home = sum(grid[h][a] for h in range(6) for a in range(6) if h > a)
    draw = sum(grid[h][a] for h in range(6) for a in range(6) if h == a)
    away = sum(grid[h][a] for h in range(6) for a in range(6) if h < a)
    return {
        "lambda_home": lam,
        "lambda_away": mu,
        "grid_0_to_5plus": grid,
        "top_scores": top,
        "p_home": home,
        "p_draw": draw,
        "p_away": away,
        "probability_sum": sum(sum(row) for row in grid),
    }
