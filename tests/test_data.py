import pandas as pd
import pytest

from app.data import ReturnsDataError, parse_returns_csv


def test_parses_with_date_column(returns_csv):
    df = parse_returns_csv(returns_csv)
    assert list(df.columns) == list("ABCDEFGH")
    assert isinstance(df.index, pd.DatetimeIndex)


def test_parses_without_date_column(returns):
    df = parse_returns_csv(returns.to_csv(index=False).encode())
    assert df.shape == returns.shape


def test_drops_incomplete_rows(returns):
    returns.iloc[3, 2] = None
    df = parse_returns_csv(returns.to_csv().encode())
    assert len(df) == len(returns) - 1


@pytest.mark.parametrize("content", [b"", b"A,B\n", b"A\n0.1\n0.2\n"])
def test_rejects_unusable_files(content):
    with pytest.raises(ReturnsDataError):
        parse_returns_csv(content)
