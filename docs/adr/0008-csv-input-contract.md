# 0008. CSV input contract and cleaning rules

- Status: Accepted
- Date: 2026-12-14

## Context

The exercise describes the file as "retornos diarios en formato ticker/fecha, el header es el ticker". The real file (`data/returns.csv`) shows what this means in practice:

- the first column holds the dates but has **no header** (`,SPY US Equity,...`);
- tickers use Bloomberg format with spaces (`SPY US Equity`);
- the **first row is entirely empty** (the first day has no previous price to compute a return from);
- returns are simple returns as decimals;
- some series have many exact zeros (BIL: 71 days, CEMB: 24), which is consistent with illiquid or cash-like ETFs, not missing data.

## Decision

`app/data.py` accepts a wide CSV (rows = dates, columns = tickers):

1. Separator auto-detected (`,` or `;`).
2. Date column detected by name (`date`/`fecha`) or because the first column parses as dates in more than 90% of rows. It becomes the index and is sorted. A date column is optional.
3. Ticker names are kept as given (stripped). Duplicated tickers are rejected.
4. Non-numeric values and ±inf become NaN. Columns with fewer than 30 valid observations are dropped, then rows with any NaN are dropped (complete-case, so Σ stays positive semi-definite). Constant columns (zero variance) are dropped.
5. At least 2 assets and 30 complete dates are required. Otherwise the request fails with 422.
6. Exact zeros are kept: they are valid returns.

## Consequences

- The provided file parses to 501 × 12 with only the empty first row dropped (`test_dataset_is_parsed`).
- Complete-case deletion can lose a lot of history when assets have very different start dates. A production version should use pairwise or EM covariance estimation, or the data pipeline described in `docs/architecture.md`.
- Returns in percent (1.5 instead of 0.015) are not auto-detected. The unit is documented in the README.
