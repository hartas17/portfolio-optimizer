# 0007. Sample means, regularised by the `max_weight` box constraint

- Status: Accepted (supersedes 0006)
- Date: 2026-12-14

## Context

ADR 0006 showed that shrinking μ toward a constant either changes nothing or makes `risk_level` irrelevant. We still need protection against estimation error in μ, and both API parameters must keep their meaning.

## Options considered

1. **Sample means + box constraints.** Jagannathan & Ma (2003, *"Risk Reduction in Large Portfolios: Why Imposing the Wrong Constraints Helps"*) show that no-short-sale and upper-bound constraints act as shrinkage: they cap how much any single mis-estimated input can drive the solution. The API already has `max_weight`.
2. **Bayes-Stein / Jorion**: shrinks toward the mean of the minimum-variance portfolio. It is still a scalar target, so it has the same problem as 0006.
3. **Black-Litterman prior with equal weights as the "market"**: `π = δ·Σ·w_eq`. The target is not constant, but equal weights are an arbitrary stand-in for market caps, and δ and τ would be made-up parameters.
4. **Resampled efficiency (Michaud)**: averages solutions over bootstrapped inputs. Robust, but 100× the compute and harder to explain.

## Decision

Use the **annualised sample mean** for μ, and rely on the long-only constraint and `max_weight` (chosen by the client) as the regularisation. The lexicographic tie-break (ADR 0004) is kept.

## Consequences

- `risk_level` binds on the real data. The volatility equals the cap at 0.10, 0.12, 0.15 and 0.18 (`test_risk_level_changes_the_answer`), and the frontier is monotone.
- With `max_weight=0.15`, no asset can exceed 15% even if its historical mean is extreme. The maximum-return solution spreads over at least 7 assets.
- The portfolio remains **backward-looking**: 2023–2025 was a strong period for tech and gold, and the high-risk solutions lean on them. This is disclosed in the README. In production, μ should come from the investment team's views (Black-Litterman on top of this model) or from a longer history. This is listed in `docs/architecture.md` as a next step.
