"""HTTP layer: POST /optimize-portfolio (multipart/form-data)."""

from __future__ import annotations

import logging
from typing import Annotated

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, Field

from app.data import ReturnsDataError, parse_returns_csv
from app.optimizer import InfeasibleProblemError, optimize

MAX_UPLOAD_BYTES = 20 * 1024 * 1024

logger = logging.getLogger("portfolio_optimizer")
logging.basicConfig(level=logging.INFO)

app = FastAPI(
    title="Portfolio Optimizer",
    version="0.1.0",
    description=(
        "Long-only mean-variance optimisation: maximise expected return subject to an "
        "annualised volatility cap (`risk_level`) and a per-asset cap (`max_weight`)."
    ),
)


class OptimizeResponse(BaseModel):
    optimal_portfolio: dict[str, float] = Field(
        description="Ticker -> weight. Weights are in [0, max_weight] and sum to 1."
    )


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/optimize-portfolio", response_model=OptimizeResponse)
async def optimize_portfolio(
    file: Annotated[UploadFile, File(description="CSV of daily returns; header = tickers.")],
    risk_level: Annotated[float, Form(gt=0, description="Max annualised volatility (0.15 = 15%).")],
    max_weight: Annotated[
        float, Form(gt=0, le=1, description="Max weight per asset (0.15 = 15%).")
    ],
) -> OptimizeResponse:
    content = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="File too large (max 20 MB).")

    try:
        returns = parse_returns_csv(content)
        # cvxpy is CPU-bound and blocking: keep it off the event loop.
        result = await run_in_threadpool(optimize, returns, risk_level, max_weight)
    except InfeasibleProblemError as exc:
        detail = {"error": str(exc)}
        if exc.min_risk_level is not None:
            detail["min_risk_level"] = round(exc.min_risk_level, 6)
        raise HTTPException(status_code=422, detail=detail) from exc
    except (ReturnsDataError, ValueError) as exc:
        raise HTTPException(status_code=422, detail={"error": str(exc)}) from exc

    logger.info(
        "optimized assets=%d obs=%d risk_level=%.4f max_weight=%.4f -> exp_ret=%.4f vol=%.4f",
        returns.shape[1],
        returns.shape[0],
        risk_level,
        max_weight,
        result.expected_return,
        result.volatility,
    )
    return OptimizeResponse(optimal_portfolio=result.weights)
