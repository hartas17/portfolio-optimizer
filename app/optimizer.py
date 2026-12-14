"""Mean-variance optimisation with a volatility cap (Markowitz, 'max return for a given risk').

    maximise    mu' w
    subject to  sqrt(w' Sigma w) <= risk_level      (annualised volatility)
                sum(w) = 1
                0 <= w_i <= max_weight

Estimators (see docs/adr/0005 and 0007):
  * Sigma: sample volatilities combined with a Ledoit-Wolf shrunk correlation matrix.
    Shrinking the correlation (not the covariance) keeps each asset's own volatility,
    which matters when the universe mixes T-bills (~1% vol) with equities (~30% vol).
  * mu: annualised sample mean. Estimation error in mu is controlled by the box constraint
    (max_weight), which caps how much any single noisy estimate can drive the portfolio.

The problem is convex (linear objective, second-order-cone constraint) and is solved exactly
by an interior point solver. It is solved lexicographically (docs/adr/0004): once the maximum
expected return r* is known, a second pass picks, among portfolios with mu'w >= r*, the one
with the lowest volatility, so the answer is unique even when several portfolios tie on return.

If the volatility cap is below the minimum attainable volatility, the problem is
infeasible and the caller receives the minimum feasible level.
"""

from __future__ import annotations

from dataclasses import dataclass

import cvxpy as cp
import numpy as np
import pandas as pd
from sklearn.covariance import ledoit_wolf

TRADING_DAYS = 252
WEIGHT_TOLERANCE = 1e-4  # weights below 0.01% are dropped as numerical noise


class InfeasibleProblemError(ValueError):
    def __init__(self, message: str, min_risk_level: float | None = None):
        super().__init__(message)
        self.min_risk_level = min_risk_level


@dataclass(frozen=True)
class Estimates:
    tickers: list[str]
    mu: np.ndarray  # annualised expected returns
    sigma: np.ndarray  # annualised covariance


@dataclass(frozen=True)
class OptimizationResult:
    weights: dict[str, float]
    expected_return: float
    volatility: float


def estimate(returns: pd.DataFrame) -> Estimates:
    x = returns.to_numpy(dtype=float)
    vol_daily = x.std(axis=0, ddof=1)
    corr, _ = ledoit_wolf((x - x.mean(axis=0)) / vol_daily)  # standardised -> correlation
    np.fill_diagonal(corr, 1.0)
    sigma = corr * np.outer(vol_daily, vol_daily) * TRADING_DAYS
    sigma = (sigma + sigma.T) / 2  # enforce exact symmetry for the solver
    mu = x.mean(axis=0) * TRADING_DAYS
    return Estimates(tickers=list(returns.columns), mu=mu, sigma=sigma)


def _psd_factor(sigma: np.ndarray) -> np.ndarray:
    """Return L such that L L' = Sigma (eigen-based, robust to tiny negative eigenvalues)."""
    vals, vecs = np.linalg.eigh(sigma)
    return vecs * np.sqrt(np.clip(vals, 0, None))


def _solve(problem: cp.Problem) -> None:
    try:
        problem.solve(solver=cp.CLARABEL)
    except cp.SolverError:
        problem.solve(solver=cp.SCS)


def min_volatility(est: Estimates, max_weight: float) -> float:
    n = len(est.tickers)
    w = cp.Variable(n)
    factor = _psd_factor(est.sigma)
    problem = cp.Problem(
        cp.Minimize(cp.norm(factor.T @ w, 2)),
        [cp.sum(w) == 1, w >= 0, w <= max_weight],
    )
    _solve(problem)
    if w.value is None:
        raise InfeasibleProblemError("Could not compute the minimum-volatility portfolio.")
    return float(problem.value)


def optimize_estimates(est: Estimates, risk_level: float, max_weight: float) -> OptimizationResult:
    n = len(est.tickers)
    if risk_level <= 0:
        raise ValueError("risk_level must be > 0 (annualised volatility, e.g. 0.15 = 15%).")
    if not 0 < max_weight <= 1:
        raise ValueError("max_weight must be in (0, 1].")
    if max_weight * n < 1 - 1e-9:
        raise InfeasibleProblemError(
            f"max_weight={max_weight} with {n} assets cannot sum to 100% "
            f"(need max_weight >= {1 / n:.4f})."
        )

    factor = _psd_factor(est.sigma)
    w = cp.Variable(n)
    vol = cp.norm(factor.T @ w, 2)
    base = [cp.sum(w) == 1, w >= 0, w <= max_weight, vol <= risk_level]

    # Stage 1: maximum expected return under the volatility cap.
    problem = cp.Problem(cp.Maximize(est.mu @ w), base)
    _solve(problem)
    if problem.status in (cp.OPTIMAL, cp.OPTIMAL_INACCURATE) and w.value is not None:
        # Stage 2: least risky portfolio that still achieves (numerically) that return.
        best = float(problem.value)
        slack = 1e-8 * max(1.0, abs(best))
        tie_break = cp.Problem(cp.Minimize(vol), [*base, est.mu @ w >= best - slack])
        _solve(tie_break)

    if w.value is None or problem.status not in (cp.OPTIMAL, cp.OPTIMAL_INACCURATE):
        floor = min_volatility(est, max_weight)
        raise InfeasibleProblemError(
            f"No portfolio satisfies risk_level={risk_level}. "
            f"Minimum attainable annualised volatility is {floor:.4f}.",
            min_risk_level=floor,
        )

    raw = np.clip(np.asarray(w.value, dtype=float), 0, max_weight)
    raw[raw < WEIGHT_TOLERANCE] = 0.0
    raw = raw / raw.sum()

    weights = {t: round(float(v), 6) for t, v in zip(est.tickers, raw, strict=True) if v > 0}
    return OptimizationResult(
        weights=dict(sorted(weights.items(), key=lambda kv: -kv[1])),
        expected_return=float(est.mu @ raw),
        volatility=float(np.sqrt(raw @ est.sigma @ raw)),
    )


def optimize(returns: pd.DataFrame, risk_level: float, max_weight: float) -> OptimizationResult:
    return optimize_estimates(estimate(returns), risk_level, max_weight)
