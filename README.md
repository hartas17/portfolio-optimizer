# Portfolio Optimizer

REST API in Python (FastAPI) that estimates an optimal long-only portfolio from a CSV of daily returns.

- **Live URL:** <https://portfolio-optimizer-production-0278b2af.up.railway.app> (Railway, see [Deploy](#deploy))
- **Interactive docs:** <https://portfolio-optimizer-production-0278b2af.up.railway.app/docs>
- **Production architecture (Question 2):** [docs/architecture.md](docs/architecture.md)
- **How and why it was built this way:** [docs/](docs/README.md) (process log, data analysis, ADRs)

## Usage

```bash
curl -X POST https://portfolio-optimizer-production-0278b2af.up.railway.app/optimize-portfolio \
  -H "Content-Type: multipart/form-data" \
  -F "file=@data/returns.csv" \
  -F "risk_level=0.12" \
  -F "max_weight=0.15"
```

```json
{"optimal_portfolio":{"SPY US Equity":0.15,"QQQM US Equity":0.15,"VUG US Equity":0.15,"IAUM US Equity":0.15,"FLIN US Equity":0.15,"BIL US Equity":0.15,"XLY US Equity":0.064249,"FTEC US Equity":0.019544,"CEMB US Equity":0.016207}}
```

| Parameter    | Type        | Meaning |
|--------------|-------------|---------|
| `file`       | CSV         | Daily simple returns as decimals, wide format: one row per date, **header = tickers**. The date column is optional (it may have no header). Assets with fewer than 30 observations are dropped, and so are dates with missing values. |
| `risk_level` | float > 0   | **Maximum annualised volatility** of the portfolio, as a decimal (`0.15` = 15%). `1.0` (100%) is effectively unconstrained. |
| `max_weight` | float (0,1] | Maximum weight per asset. Must satisfy `max_weight × n_assets ≥ 1`. |

Weights are long-only and sum to 1. Weights below 0.01% are omitted from the response.

**Errors** return `422` with a JSON `detail`. When `risk_level` is below the lowest volatility any portfolio can reach, the response includes that floor so the client can retry:

```json
{"detail":{"error":"No portfolio satisfies risk_level=0.05. Minimum attainable annualised volatility is 0.0933.","min_risk_level":0.093322}}
```

## Method

**Markowitz mean-variance, "maximum expected return for a given risk":**

```
maximise    μᵀw
subject to  √(wᵀΣw) ≤ risk_level        (annualised volatility)
            Σ wᵢ = 1
            0 ≤ wᵢ ≤ max_weight
```

- **Σ:** sample volatilities × Ledoit-Wolf shrunk correlation matrix.
- **μ:** annualised sample means. Estimation error is contained by the long-only and `max_weight` constraints.
- **Solver:** cvxpy + Clarabel (convex SOCP, global optimum). Ties on expected return are broken by choosing the lowest-volatility portfolio.

### Why this method

1. **It maps directly onto the API.** `risk_level` is literally "the maximum risk I accept" and `max_weight` is a box constraint. Min-variance or max-Sharpe would leave `risk_level` unused. Black-Litterman needs market caps and views that the input does not contain. CVaR needs longer tails than 2 years of daily data provide. ([ADR 0003](docs/adr/0003-mean-variance-with-volatility-cap.md))
2. **Volatility is the risk metric** customers and risk profiles are usually expressed in, it can be estimated reliably from the available data, and it keeps the problem convex.
3. **Exact and deterministic.** A linear objective plus a second-order-cone constraint is solved to global optimality in milliseconds. A lexicographic second pass makes the answer unique. ([ADR 0004](docs/adr/0004-convex-solver-and-lexicographic-tie-break.md))
4. **Estimators chosen on the real data, not in the abstract.** Two textbook choices were tested on `data/returns.csv` and dropped:
   - **James-Stein shrinkage of μ.** With a fully invested portfolio it is mathematically a no-op unless it shrinks 100%. On this data it did shrink 100%, which silently disabled `risk_level`. ([ADR 0006](docs/adr/0006-james-stein-mean-shrinkage.md) → [0007](docs/adr/0007-sample-means-regularised-by-box-constraints.md))
   - **Ledoit-Wolf on the covariance.** It tripled the volatility of T-bills (BIL 1.4% → 4.35%). It was replaced by shrinking only the correlations. ([ADR 0005](docs/adr/0005-covariance-estimation.md))

   The full story is in [docs/process.md](docs/process.md).

### Results on the provided dataset (`max_weight = 0.15`)

| risk_level | Expected return | Volatility | Notes |
|---|---|---|---|
| 0.05 | n/a | n/a | Infeasible: the minimum is 9.33% with 15% caps |
| 0.10 | 15.8% | 10.0% | Cash/bonds at the cap + broad equity + gold |
| 0.15 | 21.9% | 15.0% | Mostly equity, little cash |
| 1.0 (exercise example) | 24.7% | 19.6% | Cap does not bind: max return under 15% caps |

Details: [docs/data-analysis.md](docs/data-analysis.md).

### Assumptions and limitations

- 252 trading days per year. Simple returns as decimals. A single currency. Long-only and fully invested.
- μ is purely historical (2023–2025, a strong period for tech and gold), so high-risk solutions lean on those assets. In production, μ should come from forward-looking views (for example Black-Litterman on top of this model).
- No transaction costs and no current holdings (no turnover penalty).

## Project layout

```
app/
  main.py          # FastAPI app: HTTP validation and error mapping
  data.py          # CSV parsing and cleaning
  optimizer.py     # estimators + convex optimisation (cvxpy)
tests/             # unit, API and integration tests on data/returns.csv
scripts/
  analyze_returns.py   # reproduces every number in docs/
  generate_sample.py   # synthetic data generator (writes data/sample_returns.csv, not committed)
data/
  returns.csv          # dataset provided with the exercise
docs/              # process, data analysis, ADRs, production architecture
AGENTS.md          # guidance for AI agents / contributors
Dockerfile, railway.json, render.yaml, .github/workflows/ci.yml
```

## Running locally

Requires [uv](https://docs.astral.sh/uv/).

```bash
uv sync
uv run uvicorn app.main:app --reload       # http://localhost:8000/docs
uv run pytest                              # tests
uv run ruff check . && uv run ruff format --check .
uv run python scripts/analyze_returns.py   # frontier and diagnostics on data/returns.csv
```

With Docker:

```bash
docker build -t portfolio-optimizer .
docker run -p 8000:8000 portfolio-optimizer
```

## Deploy

The public instance runs on **Railway**: <https://portfolio-optimizer-production-0278b2af.up.railway.app>

- Service `portfolio-optimizer`, environment `production`, built from the `Dockerfile` (settings in `railway.json`, healthcheck on `/health`).
- Connected to this GitHub repo: every push to `main` redeploys.
- Railway injects `PORT`; the container listens on it. The instance does not sleep, so there is no cold start.

Details, verification results and how to operate it: [docs/deployment.md](docs/deployment.md). Decision: [ADR 0011](docs/adr/0011-deploy-on-railway.md).

Fallbacks: the Render Blueprint (`render.yaml`, free, sleeps when idle) or Google Cloud Run:

```bash
gcloud run deploy portfolio-optimizer --source . --region us-central1 --allow-unauthenticated
```

CI (GitHub Actions) runs lint and tests, builds the image, and runs a smoke test against the container on every push.
