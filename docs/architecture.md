# Production Architecture (Question 2)

Goal: offer the optimiser as a reliable, scalable, auditable service, for **customers** (through the web and mobile apps) and for the **investment team** (internal tools and batch rebalancing).

## Summary

| Layer | Choice | Why |
|---|---|---|
| Edge | CloudFront + WAF → API Gateway / ALB | TLS, rate limiting, protection against abuse, one entry point |
| Auth | OAuth2/JWT for users (from the main app's identity provider), API keys + usage plans for B2B or internal callers | Reuse existing identity, per-client quotas |
| API | FastAPI service (this repo), stateless containers | Already built, async I/O, OpenAPI docs for free |
| Compute | **AWS ECS Fargate** (or EKS if the company already runs Kubernetes) | No cluster to operate for a small team, CPU-based autoscaling, per-second billing |
| Async jobs | SQS + worker containers (same image, different entrypoint) | Large universes, batch rebalancing of many portfolios, retries, DLQ |
| Market data | Daily ingestion job → S3 (Parquet) + Postgres | Clients send a universe/ticker list instead of uploading CSVs; one source of truth |
| Cache | Redis (ElastiCache) | Covariance and μ estimates per (universe, window, date) are reused across requests |
| Persistence | Postgres (RDS) | Audit trail of every optimisation: inputs hash, parameters, model version, output |
| Frontend | React page in the existing web app, calling through the Rails backend (BFF) | Reuses session, permissions and design system; the optimiser is not exposed directly to browsers |
| IaC | Terraform (or AWS CDK) | Reproducible environments (dev / staging / prod) |
| CI/CD | GitHub Actions → ECR → ECS blue/green (CodeDeploy) | Tests, lint, image scan, automatic rollback on failed health checks |
| Observability | OpenTelemetry → Datadog (or CloudWatch + Grafana), Sentry for errors | Traces from client to solver; model-specific metrics |

## Diagram

```mermaid
flowchart LR
    subgraph Clients
        W[Web / Mobile app<br/>React]
        I[Internal tools<br/>Investment team]
        B[Batch rebalancer<br/>scheduled]
    end

    W --> R[Rails backend / BFF]
    R --> GW
    I --> GW
    GW[CloudFront + WAF<br/>API Gateway: auth, rate limit] --> API

    subgraph ECS Fargate - private subnets
        API[Optimizer API<br/>FastAPI, autoscaled]
        WK[Optimizer workers<br/>same image]
    end

    API -- small, sync --> API
    API -- large / batch --> Q[(SQS + DLQ)]
    B --> Q
    Q --> WK

    API & WK --> C[(Redis<br/>estimates cache)]
    API & WK --> DB[(Postgres<br/>audit + results)]
    API & WK --> S3[(S3 Parquet<br/>prices / returns)]

    ING[Market data ingestion<br/>EventBridge cron] --> S3
    ING --> EST[Nightly estimation job<br/>Σ, μ per universe] --> C

    API & WK -.-> OBS[OpenTelemetry → Datadog / Sentry]
```

## Request flows

**Synchronous (default, most customer requests).**
`POST /optimize-portfolio` with either a CSV (current contract, kept for compatibility) or `{universe_id | tickers, risk_level, max_weight}`. A universe of ~20–200 assets solves in milliseconds, so the answer comes back in the same request. Returns are read from S3/Postgres and estimates from Redis. Every call writes an audit row (input hash, parameters, `model_version`, weights, solver status, latency).

**Asynchronous (large universes, batch rebalancing of many customer portfolios).**
`POST /jobs` → `202 Accepted` + `job_id`. The message goes to SQS. Workers solve it and store the result in Postgres/S3. The client polls `GET /jobs/{id}` or receives a webhook. SQS gives retries and a dead-letter queue. Workers scale on queue depth, the API scales on CPU and latency.

## Key decisions

- **Stateless, CPU-bound service → containers with horizontal autoscaling.** Optimisation is pure CPU and has no session state, so it scales linearly by adding tasks. The solver runs in a thread pool, and Uvicorn workers ≈ vCPUs per task.
- **ECS Fargate instead of Kubernetes, by default.** For one or a few services, Kubernetes adds a control plane, upgrades and networking to operate without real benefit. If the company already has an EKS platform, the same image deploys there with an HPA. Lambda is a poor fit because of cold starts with numpy/cvxpy/scikit-learn (~300 MB) and the per-request CPU limits.
- **Separate data from computation.** In production, clients should not upload return series. A daily pipeline ingests prices, computes returns, and versions them in S3 (Parquet, partitioned by date). The API only receives parameters. Results become reproducible: same inputs + same data snapshot + same `model_version` = same portfolio.
- **Cache the expensive, shared part.** Estimating Σ and μ for a universe is the same for every customer on a given day. A nightly job precomputes it, and requests only solve the small convex problem.
- **Auditability as a requirement.** In a regulated asset manager you must be able to explain why a customer got a given portfolio on a given day. Store inputs, data snapshot ID, model version and output. Use idempotency keys on write endpoints.
- **Model versioning and safe rollouts.** `model_version` goes in every response and log. A model change is deployed first in **shadow mode** (computed and logged next to the current model, not served). It is compared offline (turnover, ex-post volatility, weight differences), then promoted. CI runs a historical backtest on a fixed dataset and fails if key metrics regress beyond a tolerance.

## CI/CD

1. **On pull request:** `ruff`, `pytest` (unit, API and numerical-property tests: weights sum to 1, caps hold, volatility ≤ cap), backtest regression, `docker build`, image scan (Trivy), smoke test against the container.
2. **On merge to `main`:** push the image to ECR tagged with the git SHA, deploy to **staging** automatically, run contract tests.
3. **To production:** manual approval → ECS blue/green with CodeDeploy, shifting traffic gradually. Automatic rollback on 5xx, latency or health-check alarms.
4. **Infrastructure** changes go through `terraform plan` in the PR and `apply` from the pipeline, never from a laptop.

## Observability and operations

- **Technical metrics:** p50/p95/p99 latency, error rate, CPU, queue depth and message age, cache hit rate.
- **Model metrics:** solver time and status, **rate of infeasible requests** (it signals bad defaults in the UI), covariance shrinkage intensity, weight concentration, turnover against the previous solution.
- **Alerts:** SLO on availability and p95 latency, a DLQ that is not empty, stale market data (ingestion did not run).
- **Logs:** structured JSON with `request_id`, `model_version` and `client_id`, no customer PII.

## Security

- The service runs in private subnets. Only the gateway is public. Secrets live in AWS Secrets Manager. IAM roles are least-privilege per task.
- Data is encrypted at rest (RDS, S3, ElastiCache) and in transit (TLS).
- Input limits: file size, number of assets and observations, and per-client timeouts, so one huge request cannot starve the service.
- WAF rules and per-key rate limits on the gateway.

## Possible evolution

- Add constraints required by investment policies (sector / asset-class limits, turnover, minimum position size). This needs no infrastructure change, only more cvxpy constraints.
- Black-Litterman on top of the current estimators, to combine the investment team's views with market equilibrium.
- A small internal UI (React) for the investment team to run what-if scenarios and compare model versions.
