# 0002. Python 3.12 + FastAPI + uv

- Status: Accepted
- Date: 2026-12-14

## Context

The exercise requires a Python REST service with a `multipart/form-data` POST endpoint. The numerical stack (numpy, pandas, cvxpy, scikit-learn) only has wheels for some Python versions. The local machine had Python 3.15, for which cvxpy had no wheels.

## Options considered

1. **Flask**: minimal and well known, but input validation, OpenAPI docs and async upload handling must be added by hand.
2. **Django / DRF**: far too heavy for one stateless endpoint.
3. **FastAPI**: declarative validation of form fields (`gt=0`, `le=1`), automatic OpenAPI/Swagger at `/docs` (useful for the reviewers), async file upload, Pydantic response models.

Packaging: pip + requirements.txt, Poetry, or **uv** (fast, a lockfile with hashes, manages the Python version itself).

## Decision

FastAPI on Uvicorn, Python pinned to **3.12** (`.python-version`, `requires-python >=3.12,<3.14`), dependencies managed with **uv** and locked in `uv.lock`. Lint and format with ruff, tests with pytest.

## Consequences

- `uv sync` reproduces the exact environment locally, in CI and in Docker (`--frozen`).
- The optimiser is CPU-bound and blocking, so it runs in a thread pool (`run_in_threadpool`) to avoid blocking the event loop. Horizontal scaling comes from Uvicorn workers and containers (see `docs/architecture.md`).
