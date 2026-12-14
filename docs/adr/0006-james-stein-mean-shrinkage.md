# 0006. James-Stein shrinkage of expected returns

- Status: **Superseded by [0007](0007-sample-means-regularised-by-box-constraints.md)**
- Date: 2026-12-14

## Context

Expected returns are the noisiest input of a Markowitz model. Max-return optimisers are "error maximisers": they overweight whichever assets had a lucky sample. A standard remedy is to shrink the sample means toward a common target.

## Decision (original)

Shrink μ toward the cross-sectional grand mean with a data-driven James-Stein intensity:

```
s = clip( (N − 3) · avg_var / (T · Σ(μᵢ − μ̄)²), 0, 1 )
μ_shrunk = (1 − s)·μ + s·μ̄
```

with an environment variable `MEAN_SHRINKAGE` to fix `s`.

## Why it was superseded

Two findings, reproduced in `docs/analysis-output.md` ("Experiment" section):

1. **On the real dataset, s = 2.05 before clipping, so it is clipped to 1.** Only 1 of the 12 ETFs has a mean that differs significantly from zero at 5%. With s = 1, every asset has the same μ, the objective is flat, and (thanks to ADR 0004) the result is always the **minimum-variance portfolio, whatever `risk_level` is**. The example request from the exercise (`risk_level=1.0`) and `risk_level=0.15` returned the same portfolio. That breaks the API contract: a parameter the client sends would be silently ignored.
2. **For any s < 1, the shrinkage has no effect at all.** Because Σwᵢ = 1, `μ_shrunkᵀw = (1 − s)·μᵀw + s·μ̄`, which is an increasing affine transformation of the original objective. The optimal weights are identical for s = 0, 0.5, 0.9 and 0.99, as the experiment table shows. Shrinking toward a *constant* target is therefore an on/off switch between "classic Markowitz" and "minimum variance", not a gradual regularisation.

The idea (do not trust raw means) is still right. The mechanism is wrong for a fully invested portfolio. A meaningful prior needs a **non-constant target** (for example CAPM/equilibrium returns as in Black-Litterman), which the input data cannot provide.

## Consequences

Replaced by ADR 0007. The `MEAN_SHRINKAGE` variable was removed.
