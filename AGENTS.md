# AGENTS.md

Guidance for AI coding agents (and humans) working on this repository.

## What this is

A FastAPI service, `POST /optimize-portfolio`, that takes a CSV of daily returns plus `risk_level` and `max_weight`, and returns long-only portfolio weights. It is a take-home exercise for Fintual (Investments team). The statement is in `docs/exercise.md`.

## Before changing anything, read

1. `docs/process.md`: how the current design was reached, including two design flaws found on real data.
2. `docs/adr/README.md`: the decisions in force. **ADR 0006 is superseded. Do not reintroduce shrinkage of μ toward a constant** (it is a no-op for s < 1 and disables `risk_level` for s = 1; see ADR 0006).

## Commands

```bash
uv sync                                   # install (Python 3.12, locked by uv.lock)
uv run pytest                             # all tests must pass
uv run ruff check . && uv run ruff format --check .
uv run uvicorn app.main:app --reload      # local server, docs at /docs
uv run python scripts/analyze_returns.py --out docs/analysis-output.md  # numbers used in docs/
```

## Layout

- `app/main.py`: HTTP layer only (validation, error mapping, logging). No maths here.
- `app/data.py`: CSV parsing and cleaning (ADR 0008).
- `app/optimizer.py`: estimators (`estimate`) and the convex problem (`optimize_estimates`). Pure functions with no I/O, testable without HTTP.
- `tests/`: unit, API and integration tests (`test_fintual_dataset.py` uses `data/returns.csv`).
- `data/returns.csv`: dataset provided with the exercise. **Do not modify.** Synthetic data can be generated with `scripts/generate_sample.py` (not committed).
- `docs/`: process, data analysis, ADRs, production architecture.

## Invariants (keep these tested)

- The response body is exactly `{"optimal_portfolio": {ticker: weight}}`. Do not add keys without an ADR (ADR 0009).
- Weights are ≥ 0 and ≤ `max_weight`, and they sum to 1 (±1e-4).
- Portfolio volatility ≤ `risk_level`, and **`risk_level` must change the answer when it binds** (`test_risk_level_changes_the_answer`).
- Individual asset volatilities in Σ equal the sample volatilities (`test_covariance_keeps_sample_volatilities`).
- An infeasible `risk_level` returns 422 with `min_risk_level`. Never return a portfolio that exceeds the client's limit.
- Units: `risk_level` = annualised volatility as a decimal, returns as decimals, 252 trading days.

## When you change the model, the API contract or the deployment

1. Write a new ADR in `docs/adr/` from `template.md`. If it replaces an earlier decision, mark the old one `Superseded by NNNN`. Do not rewrite accepted ADRs.
2. Add a regression test that would have caught the problem.
3. Regenerate `docs/analysis-output.md` with `uv run python scripts/analyze_returns.py --out docs/analysis-output.md` (CI fails if it is stale).
4. Update `docs/data-analysis.md` if the numbers changed, and add an entry to `docs/process.md`.

## Conventions

- Code, comments and docs in English.
- Ruff (line length 100). Type hints on public functions.
- Deployment and pushes to GitHub are done by the author, not by agents. The live instance is on Railway (see `docs/deployment.md`); `main` auto-deploys.
- This is a personal project of the GitHub account `hartas17`. Push over SSH via the `github-personal` host alias, never with a work account.
