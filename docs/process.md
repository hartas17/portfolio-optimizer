# Process: how we got here

A chronological log of how the solution was built, including the wrong turns. It was developed with an AI coding agent (Claude Code), with the decisions reviewed by the author. The decisions themselves are in [adr/](adr/README.md). This page explains the order and the reasons.

## 1. Understanding the problem

- Read the exercise ([exercise.md](exercise.md)) and the job posting (Software Engineer, Investments team; stack Python/Rails/React; emphasis on CI/CD, architecture and clear communication).
- Constraints taken from the statement: a fixed endpoint, method and multipart format; an **exact response shape**; free choice of risk metric, objective and model.
- Key interpretation decision: what does `risk_level` mean? The example uses `1.0`. It was defined as the **maximum annualised volatility as a decimal**, so 1.0 = 100% means "no effective limit" ([ADR 0003](adr/0003-mean-variance-with-volatility-cap.md)).

## 2. First version (synthetic data)

The provided CSV was not available at first, so a synthetic dataset was generated (`scripts/generate_sample.py`, 20 tickers × 3 years, one-factor correlation) to build against.

- FastAPI service, input parsing, and a cvxpy model: max return s.t. vol ≤ `risk_level`, `0 ≤ w ≤ max_weight`, Σw = 1 (ADRs [0002](adr/0002-python-fastapi-uv.md), [0003](adr/0003-mean-variance-with-volatility-cap.md)).
- "Robust" estimators chosen up front: Ledoit-Wolf on the covariance, James-Stein shrinkage on the means (ADRs [0005](adr/0005-covariance-estimation.md) v1 and [0006](adr/0006-james-stein-mean-shrinkage.md)).
- **First surprise:** a test expecting the highest-μ assets failed. James-Stein shrank the means 100% (their differences were not significant), so the objective was flat and the solver returned an arbitrary vertex. Fix: a **lexicographic tie-break** (max return, then min volatility among ties) ([ADR 0004](adr/0004-convex-solver-and-lexicographic-tie-break.md)).
- Solver noise produced a 0.001% weight. Fix: a 0.01% threshold and a tighter slack.
- Docker image, Render Blueprint and GitHub Actions CI ([ADR 0010](adr/0010-packaging-deployment-ci.md)). Production architecture written ([architecture.md](architecture.md)).

At this point the James-Stein behaviour (always minimum variance) was flagged as something to watch: on the synthetic data `risk_level` had no effect.

## 3. Testing on the real dataset

`data/returns.csv` (the file provided with the exercise) was added. It parsed correctly on the first try: the unnamed date column, the empty first row and the Bloomberg tickers were already handled ([ADR 0008](adr/0008-csv-input-contract.md)). Running the model on it produced two findings that changed the design.

### Finding 1: the mean shrinkage silently disabled `risk_level`

- James-Stein intensity on the real data: **2.05 → clipped to 1**. Only 1 of 12 ETFs has a mean significantly different from zero.
- Result: the same minimum-variance portfolio for `risk_level` = 0.10, 0.15, 0.20 and 1.0. The example request from the exercise would ignore one of its two parameters.
- While investigating, a second, more basic issue appeared: with a fully invested portfolio, **shrinking μ toward a constant cannot change the optimal weights unless the shrinkage is 100%**. `μ_sᵀw = (1−s)μᵀw + s·μ̄` is an increasing affine transformation of the objective. The experiment (s = 0, 0.5, 0.9, 0.99 → identical portfolios; s = 1 → min variance) is in [analysis-output.md](analysis-output.md).
- Decision: supersede ADR 0006 with [ADR 0007](adr/0007-sample-means-regularised-by-box-constraints.md). Use sample means, with the long-only and `max_weight` constraints as the regularisation (Jagannathan & Ma, 2003). Remove the `MEAN_SHRINKAGE` setting.

### Finding 2: covariance shrinkage tripled the volatility of T-bills

- The per-asset volatilities after Ledoit-Wolf did not match the sample: **BIL 1.39% → 4.35%**, CEMB 4.85% → 6.29%. The cause: sklearn's Ledoit-Wolf target is `σ̄²·I` (every asset gets the average variance), which is a poor target when vols range from 1.4% to 37%.
- Three estimators were compared (sample, LW covariance, LW correlation). Decision: **Ledoit-Wolf on the correlation matrix, rescaled with the sample volatilities** ([ADR 0005](adr/0005-covariance-estimation.md), revised).

### Verification

- The volatility now equals `risk_level` whenever the cap binds (0.10 / 0.12 / 0.15 / 0.18), and the frontier is monotone ([data-analysis.md](data-analysis.md)).
- Regression tests were added for each finding: `test_risk_level_changes_the_answer`, `test_covariance_keeps_sample_volatilities`, `test_equal_means_fall_back_to_min_variance`, plus integration tests on the real file (`tests/test_fintual_dataset.py`). 23 tests pass.
- `scripts/analyze_returns.py` reproduces every number quoted in the docs.

## 4. Deployment

- Published to GitHub as `hartas17/portfolio-optimizer`. The first HTTPS push failed with 403 because git used the active `gh` account (a work account). Fixed by pointing the remote to the SSH alias `github-personal`, and pinning the personal identity in the repo's local git config.
- Railway was chosen over the Render plan of ADR 0010. Creating a new Railway project failed (`Free plan resource provision limit exceeded`), so the service was created inside the author's existing Railway project after stopping an unused service there.
- The Railway CLI linked the folder to the project's *other* service by default; it was unlinked before any upload, and the deploy was done from GitHub instead. Lesson: always check `railway status` before `railway up`.
- Live at <https://portfolio-optimizer-production-0278b2af.up.railway.app>. Health, the exercise's example request, a binding `risk_level` and the 422 path were verified against the live URL. See [deployment.md](deployment.md) and [ADR 0011](adr/0011-deploy-on-railway.md).

## 5. Lessons

- **Test on the real data early.** Both design flaws were invisible on synthetic data built with the same assumptions as the model.
- **"Robust" techniques need to be checked against the actual objective and constraints.** Two textbook techniques (James-Stein, Ledoit-Wolf with a scalar target) each looked reasonable in isolation, and each hurt here.
- **Every API parameter should have an observable effect.** Testing for it (`risk_level` binds) caught a silent failure that the type checks and happy-path tests missed.

## 6. Known limitations and next steps

- μ is purely historical (2023–2025, a strong period for tech and gold). Next step: Black-Litterman with the investment team's views, or longer histories.
- No transaction costs or current holdings (no turnover penalty). Both are easy to add as cvxpy terms.
- Complete-case handling of missing data. Use pairwise or EM estimation for universes with different start dates.
- CVaR as an alternative risk metric once longer histories are available.
- Out-of-sample backtest (rolling window) to compare estimators on realised volatility and turnover.
