"""Generate a synthetic daily-returns CSV (wide format, header = tickers) for local testing."""

import argparse

import numpy as np
import pandas as pd

TICKERS = [
    "AAPL", "MSFT", "GOOGL", "AMZN", "NVDA", "META", "JPM", "V", "JNJ", "PG",
    "XOM", "KO", "PEP", "WMT", "DIS", "TLT", "IEF", "GLD", "VNQ", "EEM",
]  # fmt: skip


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--days", type=int, default=756)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--out", default="data/sample_returns.csv")
    args = parser.parse_args()

    rng = np.random.default_rng(args.seed)
    n = len(TICKERS)
    ann_vol = rng.uniform(0.06, 0.45, n)
    ann_ret = 0.02 + 0.35 * ann_vol + rng.normal(0, 0.03, n)

    # One-factor correlation structure plus idiosyncratic noise.
    beta = rng.uniform(0.2, 0.9, n)
    corr = np.outer(beta, beta)
    np.fill_diagonal(corr, 1.0)
    cov = np.outer(ann_vol, ann_vol) * corr / 252

    returns = rng.multivariate_normal(ann_ret / 252, cov, size=args.days)
    dates = pd.bdate_range(end="2024-12-31", periods=args.days)
    df = pd.DataFrame(returns.round(6), index=dates, columns=TICKERS)
    df.index.name = "date"
    df.to_csv(args.out)
    print(f"wrote {args.out}: {df.shape[0]} days x {df.shape[1]} tickers")


if __name__ == "__main__":
    main()
