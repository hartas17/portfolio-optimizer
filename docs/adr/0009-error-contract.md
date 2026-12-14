# 0009. Error contract: 422 with the minimum feasible risk

- Status: Accepted
- Date: 2026-12-14

## Context

Some valid-looking requests have no solution:
- `risk_level` below the lowest volatility any portfolio can reach under the caps (9.33% on the real data with `max_weight=0.15`);
- `max_weight · N < 1` (weights cannot add up to 100%);
- a file that cannot be parsed or has too little data.

Returning a "closest" portfolio silently would violate the client's stated risk limit. Returning a bare error leaves the client guessing.

## Decision

- Validation and infeasibility errors return **HTTP 422** with `{"detail": {"error": "<message>"}}`.
- When the volatility cap is infeasible, the service also computes and returns `min_risk_level` (the minimum-variance volatility under the same caps), so a client or UI can retry or explain the limit to the user.
- Uploads over 20 MB return 413. Field-level validation (`risk_level > 0`, `0 < max_weight ≤ 1`) is done by FastAPI and also returns 422.
- The success response contains **only** `optimal_portfolio`, exactly as the exercise specifies. Expected return and volatility are logged, not returned.

## Consequences

- The client's risk limit is never exceeded silently.
- `min_risk_level` costs one extra solve, and only on the error path.
- Adding the portfolio metrics to the response later is a backward-compatible change (a new key).
