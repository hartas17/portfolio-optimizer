"""Parsing and validation of the returns CSV.

Expected layout (wide format): one row per date, one column per ticker, header = tickers.
A leading date column is optional and auto-detected.

    date,AAPL,MSFT,GOOG
    2024-01-02,0.0012,-0.0031,0.0005
    ...
"""

from __future__ import annotations

import io

import numpy as np
import pandas as pd

MIN_OBSERVATIONS = 30
MIN_ASSETS = 2


class ReturnsDataError(ValueError):
    """The uploaded file cannot be turned into a usable returns matrix."""


def _looks_like_dates(series: pd.Series) -> bool:
    if pd.api.types.is_numeric_dtype(series):
        return False
    parsed = pd.to_datetime(series, errors="coerce", format="mixed")
    return parsed.notna().mean() > 0.9


def parse_returns_csv(content: bytes) -> pd.DataFrame:
    """Return a DataFrame (rows = dates, columns = tickers) of daily simple returns."""
    if not content or not content.strip():
        raise ReturnsDataError("The uploaded file is empty.")

    try:
        df = pd.read_csv(io.BytesIO(content), sep=None, engine="python")
    except Exception as exc:  # pandas raises several parser error types
        raise ReturnsDataError(f"Could not parse CSV: {exc}") from exc

    if df.empty:
        raise ReturnsDataError("The CSV has no rows.")

    # Detect and move a date column (first column, or any column named like 'date') to the index.
    first = df.columns[0]
    named_date = [c for c in df.columns if str(c).strip().lower() in {"date", "fecha", "dates"}]
    date_col = named_date[0] if named_date else (first if _looks_like_dates(df[first]) else None)
    if date_col is not None:
        df[date_col] = pd.to_datetime(df[date_col], errors="coerce", format="mixed")
        df = df.dropna(subset=[date_col]).set_index(date_col).sort_index()
    elif str(first).startswith("Unnamed"):
        df = df.drop(columns=first)

    df.columns = [str(c).strip() for c in df.columns]
    if df.columns.duplicated().any():
        dupes = sorted(set(df.columns[df.columns.duplicated()]))
        raise ReturnsDataError(f"Duplicated tickers in header: {dupes}")

    df = df.apply(pd.to_numeric, errors="coerce").replace([np.inf, -np.inf], np.nan)

    # Drop assets without enough history, then dates with any missing value.
    df = df.dropna(axis=1, thresh=MIN_OBSERVATIONS).dropna(axis=0, how="any")

    # A constant series has zero variance and carries no information.
    df = df.loc[:, df.std(ddof=1) > 0]

    if df.shape[1] < MIN_ASSETS:
        raise ReturnsDataError(
            f"Need at least {MIN_ASSETS} assets with {MIN_OBSERVATIONS}+ valid observations."
        )
    if df.shape[0] < MIN_OBSERVATIONS:
        raise ReturnsDataError(
            f"Need at least {MIN_OBSERVATIONS} dates with complete data, got {df.shape[0]}."
        )
    return df
