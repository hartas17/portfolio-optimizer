# Architecture Decision Records

Each ADR records one decision: the context, the options considered, what was chosen and its consequences. ADRs are never rewritten after they are accepted. A decision that changes gets a new ADR that **supersedes** the old one, so the history of how we got here stays readable.

Format: [Michael Nygard's template](https://cognitect.com/blog/2011/11/15/documenting-architecture-decisions), see [template.md](template.md).

| # | Decision | Status |
|---|---|---|
| [0001](0001-record-architecture-decisions.md) | Record architecture decisions | Accepted |
| [0002](0002-python-fastapi-uv.md) | Python 3.12 + FastAPI + uv | Accepted |
| [0003](0003-mean-variance-with-volatility-cap.md) | Markowitz: max return subject to a volatility cap | Accepted |
| [0004](0004-convex-solver-and-lexicographic-tie-break.md) | cvxpy/Clarabel with a lexicographic tie-break | Accepted |
| [0005](0005-covariance-estimation.md) | Covariance: sample vols + Ledoit-Wolf shrunk correlation | Accepted (revised during development) |
| [0006](0006-james-stein-mean-shrinkage.md) | James-Stein shrinkage of expected returns | **Superseded by 0007** |
| [0007](0007-sample-means-regularised-by-box-constraints.md) | Sample means, regularised by `max_weight` | Accepted |
| [0008](0008-csv-input-contract.md) | CSV input contract and cleaning rules | Accepted |
| [0009](0009-error-contract.md) | Error contract: 422 with the minimum feasible risk | Accepted |
| [0010](0010-packaging-deployment-ci.md) | Docker image, Render deploy, GitHub Actions CI | Accepted; Render part **superseded by 0011** |
| [0011](0011-deploy-on-railway.md) | Deploy the review instance on Railway | Accepted |

Production architecture (Question 2 of the exercise) is in [../architecture.md](../architecture.md). It is a proposal, not a decision already applied in this repo.
