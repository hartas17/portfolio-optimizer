import numpy as np
import pytest

from app.optimizer import (
    Estimates,
    InfeasibleProblemError,
    estimate,
    min_volatility,
    optimize,
    optimize_estimates,
)


def test_constraints_hold(returns):
    res = optimize(returns, risk_level=0.12, max_weight=0.3)
    w = np.array(list(res.weights.values()))
    assert w.sum() == pytest.approx(1, abs=1e-4)
    assert (w >= 0).all() and (w <= 0.3 + 1e-6).all()
    assert res.volatility <= 0.12 + 1e-4


def test_loose_risk_is_return_maximising(returns):
    # With a non-binding vol cap the solution fills the highest-mu assets up to the cap.
    res = optimize(returns, risk_level=10.0, max_weight=0.25)
    mu = estimate(returns).mu
    top4 = {returns.columns[i] for i in np.argsort(mu)[-4:]}
    assert set(res.weights) == top4


def test_higher_risk_gives_higher_return(returns):
    low = optimize(returns, risk_level=0.08, max_weight=0.5)
    high = optimize(returns, risk_level=0.20, max_weight=0.5)
    assert high.expected_return > low.expected_return


def test_risk_level_binds_when_below_unconstrained_vol(returns):
    unconstrained = optimize(returns, risk_level=10.0, max_weight=0.5)
    cap = unconstrained.volatility * 0.7
    res = optimize(returns, risk_level=cap, max_weight=0.5)
    assert res.volatility == pytest.approx(cap, rel=1e-3)


def test_equal_means_fall_back_to_min_variance(returns):
    # Regression for ADR 0004: ties on expected return resolve to the least risky portfolio.
    est = estimate(returns)
    flat = Estimates(est.tickers, np.full_like(est.mu, est.mu.mean()), est.sigma)
    res = optimize_estimates(flat, risk_level=10.0, max_weight=0.5)
    assert res.volatility == pytest.approx(min_volatility(flat, 0.5), rel=1e-3)


def test_risk_below_minimum_is_infeasible(returns):
    floor = min_volatility(estimate(returns), max_weight=0.5)
    with pytest.raises(InfeasibleProblemError) as exc:
        optimize(returns, risk_level=floor * 0.5, max_weight=0.5)
    assert exc.value.min_risk_level == pytest.approx(floor, rel=1e-3)


def test_max_weight_too_small_is_infeasible(returns):
    with pytest.raises(InfeasibleProblemError):
        optimize(returns, risk_level=1.0, max_weight=0.1)  # 8 assets * 0.1 < 1


def test_covariance_keeps_sample_volatilities(returns):
    # Regression for ADR 0005: shrinkage must not move individual asset volatilities.
    est = estimate(returns)
    sample_vol = returns.std(ddof=1).to_numpy() * np.sqrt(252)
    np.testing.assert_allclose(np.sqrt(np.diag(est.sigma)), sample_vol, rtol=1e-9)
