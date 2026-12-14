# 0004. cvxpy/Clarabel with a lexicographic tie-break

- Status: Accepted
- Date: 2026-12-14

## Context

The problem in ADR 0003 has a linear objective and one second-order-cone constraint, so it is convex. It can be solved either with a generic non-linear optimiser (scipy SLSQP) or as a conic program.

Also, a linear objective can have **several optimal portfolios** with the same expected return (for example when two assets have equal μ, or, as found in ADR 0006, when all μ are equal). The solver then returns an arbitrary vertex of that set, so the API output would not be deterministic in any meaningful sense.

## Options considered

1. **scipy SLSQP**: no extra dependency, but a local method. It is sensitive to the starting point and the tolerances, and it handles the non-smooth √ poorly.
2. **cvxpy + Clarabel** (interior point, conic): global optimum with an optimality certificate, infeasibility is detected cleanly, constraints are declared the same way they are written on paper. SCS is a fallback solver.
3. Tie-break with a small risk penalty in the objective (`μᵀw − ε·wᵀΣw`): this mixes scales and changes the solution slightly.
4. **Lexicographic** tie-break: solve for the maximum return r\*, then minimise volatility subject to `μᵀw ≥ r* − slack`.

## Decision

cvxpy with Clarabel (SCS as fallback) and a **two-stage lexicographic** solve: maximise return, then among portfolios that reach (numerically) the same return, return the one with the lowest volatility. Σ is passed as a factor `L` (Σ = LLᵀ, eigen-decomposition clipped at 0), so the constraint is `‖Lᵀw‖₂ ≤ risk_level`. This stays valid if Σ has tiny negative eigenvalues.

Post-processing: weights below 0.01% are treated as numerical noise and dropped, and the rest are renormalised to sum to 1.

## Consequences

- Deterministic and economically sensible answer: when return cannot tell portfolios apart, take less risk.
- Two solves per request. Each takes a few milliseconds for a universe of this size, so the cost does not matter.
- The `slack` in stage 2 (`1e-8`) and the 0.01% weight threshold were tuned after a test found a 1e-5 weight on an asset caused by solver tolerance.
