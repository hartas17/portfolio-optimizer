"""Integration tests against the dataset provided with the exercise (data/returns.csv)."""

from pathlib import Path

import numpy as np
import pytest

from app.data import parse_returns_csv
from app.optimizer import optimize

DATASET = Path(__file__).resolve().parents[1] / "data" / "returns.csv"


@pytest.fixture(scope="module")
def fintual_returns():
    return parse_returns_csv(DATASET.read_bytes())


def test_dataset_is_parsed(fintual_returns):
    # Unnamed date column, Bloomberg-style tickers, first row entirely empty.
    assert fintual_returns.shape == (501, 12)
    assert "SPY US Equity" in fintual_returns.columns


def test_example_request_from_the_exercise(fintual_returns):
    res = optimize(fintual_returns, risk_level=1.0, max_weight=0.15)
    w = np.array(list(res.weights.values()))
    assert w.sum() == pytest.approx(1, abs=1e-4)
    assert w.max() <= 0.15 + 1e-6


@pytest.mark.parametrize("risk_level", [0.10, 0.12, 0.15])
def test_risk_level_changes_the_answer(fintual_returns, risk_level):
    # Regression for ADR 0007: the volatility cap must bind on real data.
    res = optimize(fintual_returns, risk_level=risk_level, max_weight=0.15)
    assert res.volatility == pytest.approx(risk_level, rel=1e-3)
