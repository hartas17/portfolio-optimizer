import numpy as np
import pandas as pd
import pytest


@pytest.fixture
def returns() -> pd.DataFrame:
    rng = np.random.default_rng(0)
    n_days, tickers = 500, ["A", "B", "C", "D", "E", "F", "G", "H"]
    vols = np.linspace(0.05, 0.40, len(tickers)) / np.sqrt(252)
    means = np.linspace(0.02, 0.15, len(tickers)) / 252
    data = rng.normal(means, vols, size=(n_days, len(tickers)))
    idx = pd.bdate_range("2022-01-03", periods=n_days, name="date")
    return pd.DataFrame(data, index=idx, columns=tickers)


@pytest.fixture
def returns_csv(returns: pd.DataFrame) -> bytes:
    return returns.to_csv().encode()
