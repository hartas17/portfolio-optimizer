# 0003. Markowitz: maximise expected return subject to a volatility cap

- Status: Accepted
- Date: 2026-12-14

## Context

The API receives two parameters: `risk_level` ("nivel máximo de riesgo permitido") and `max_weight`. The exercise lets us choose the risk metric, the optimality criterion and the model. The input contains only historical daily returns: no market caps, no views, no benchmark. The provided dataset (`data/returns.csv`) has 12 ETFs and 501 usable days (about 2 years).

## Options considered

| Model / metric | Fit with the inputs | Verdict |
|---|---|---|
| Markowitz, **min variance** | Ignores `risk_level` entirely | Rejected: one parameter would be dead |
| Markowitz, **max Sharpe** | Ignores `risk_level`, and it is highly sensitive to μ | Rejected |
| Markowitz, **max return s.t. vol ≤ risk_level** | `risk_level` is literally the maximum risk, `max_weight` is a box constraint | **Chosen** |
| Mean-CVaR (Rockafellar-Uryasev) | Valid LP. But 501 days gives about 25 observations in the 5% tail, so the tail estimate is very noisy | Rejected for now; a natural extension |
| Black-Litterman | Needs equilibrium weights (market caps) and views, which are not in the input | Rejected; could be added on top later |
| Risk parity / HRP | No natural "maximum risk" parameter | Rejected |

Risk metric: **annualised volatility**. It is the metric customers and risk profiles are usually expressed in, it can be estimated reliably from 2 years of daily data, and it keeps the problem convex (a second-order cone).

## Decision

```
maximise    μᵀw
subject to  √(wᵀΣw) ≤ risk_level     (annualised, decimal: 0.15 = 15%)
            Σ wᵢ = 1,  0 ≤ wᵢ ≤ max_weight   (long-only, fully invested)
```

`risk_level` is the **maximum annualised volatility as a decimal**. Annualisation uses 252 trading days.

## Consequences

- Both API parameters always matter: the frontier in `docs/analysis-output.md` shows the result changing between `risk_level` 0.10, 0.12, 0.15 and 0.18 on the real dataset.
- With the example from the exercise (`risk_level=1.0`), the cap does not bind and the answer is the maximum-return portfolio under the 15% caps (vol ≈ 19.6%). This is the expected behaviour for "100% maximum volatility".
- A `risk_level` below the lowest attainable volatility (9.33% with `max_weight=0.15` on this dataset) has no solution, see ADR 0009.
- Long-only and fully invested are assumptions (no shorting, no leverage, no cash outside the universe). Cash-like assets such as BIL act as the low-risk sleeve.
