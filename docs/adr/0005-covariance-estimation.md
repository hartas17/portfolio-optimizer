# 0005. Covariance: sample volatilities + Ledoit-Wolf shrunk correlation

- Status: Accepted (revised during development, see "History")
- Date: 2026-12-14

## Context

Σ drives the volatility constraint. The sample covariance of N assets from T observations is noisy when T/N is small, and its smallest eigenvalues are underestimated, which makes optimisers trust "fake" diversification. The real dataset has N = 12 and T = 501 (T/N ≈ 42). The universe mixes very different risk levels: BIL (T-bills) has 1.4% annual vol and SOXX (semiconductors) 37%. The sample covariance has a condition number of about 2,300.

## Options considered

1. **Sample covariance**: unbiased, but noisy and ill-conditioned.
2. **Ledoit-Wolf on the covariance** (`sklearn.covariance.ledoit_wolf`): shrinks toward `σ̄²·I`, the same variance for every asset.
3. **Ledoit-Wolf on the correlation matrix**, rescaled with the sample volatilities: shrinks only the off-diagonal structure.
4. Factor models / constant-correlation target: more structure, but needs more assumptions than this exercise justifies.

## Decision

Option 3: standardise returns, estimate the Ledoit-Wolf shrunk correlation (intensity ≈ 0.047 on this dataset), and rebuild `Σ = D·R·D` with the sample volatilities `D`, annualised ×252.

## History

The first version used option 2. Testing with `data/returns.csv` showed that the scalar target `σ̄²·I` pulls every asset's variance toward the cross-sectional average. That **tripled BIL's volatility (1.39% → 4.35%)** and raised CEMB from 4.85% to 6.29%. In a universe where T-bills are the low-risk anchor, this bias makes the low end of the frontier wrong (the cash-like sleeve looks much riskier than it is). Option 3 keeps individual volatilities exactly (checked by `test_covariance_keeps_sample_volatilities`) and still regularises the correlations.

| Estimator | BIL vol | CEMB vol | Min attainable vol (max_weight 0.15) |
|---|---|---|---|
| Sample | 1.39% | 4.85% | 9.49% |
| LW covariance (v1) | 4.35% | 6.29% | 9.42% |
| **LW correlation (current)** | **1.39%** | **4.84%** | **9.33%** |

## Consequences

- Individual volatilities match what an analyst computes from the data, so the results can be explained to a reviewer.
- The shrinkage intensity is small here (T/N is large enough). With bigger universes it grows automatically.
