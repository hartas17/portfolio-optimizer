# 0010. Docker image, Render deploy, GitHub Actions CI

- Status: Accepted. The choice of Render was **superseded by [0011](0011-deploy-on-railway.md)** (Railway); the Docker image and CI still apply.
- Date: 2026-12-14

## Context

The exercise requires a publicly reachable URL. The service is stateless, needs about 300 MB of scientific Python dependencies, and has negligible traffic for the review.

## Options considered

| Option | Pros | Cons |
|---|---|---|
| **Render (Docker, free tier)** | Deploys from the GitHub repo via `render.yaml`, HTTPS included, zero infrastructure | Free instances sleep when idle (cold start of ~30–60 s on the first request) |
| Google Cloud Run | Scales to zero, generous free tier, production-grade | Needs a GCP project and billing account |
| Fly.io / Railway | Simple | Free tiers have changed often |
| AWS Lambda | Cheap | Package size and cold start with numpy/cvxpy/sklearn; awkward multipart handling |

## Decision

- A **single Docker image** (`python:3.12-slim` + uv, `uv sync --frozen --no-dev`, non-root user, `HEALTHCHECK` on `/health`). It runs unchanged on Render, Cloud Run, ECS or Kubernetes.
- **Render** for the review deployment (`render.yaml` Blueprint, auto-deploy on push to `main`). Cloud Run instructions are in the README as an alternative.
- **GitHub Actions**: ruff, ruff format check, pytest, then a docker build and a smoke test that sends a real request to the container.

## Consequences

- The first request after a period of inactivity can be slow on the Render free tier. Reviewers should be told, or a paid instance used during the review window.
- The production setup (autoscaling, auth, observability, async jobs) is described in `docs/architecture.md`. It is intentionally not built for the exercise.
