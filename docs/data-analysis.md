# Data analysis: `data/returns.csv`

All numbers below come from `uv run python scripts/analyze_returns.py` (full output in [analysis-output.md](analysis-output.md)).

## The dataset

- 12 US-listed ETFs in Bloomberg ticker format (`SPY US Equity`, …), daily simple returns.
- 502 rows, from 2023-05-15 to 2025-05-14. The first row is empty (there is no return on the first day), so **501 usable days** remain, about 2 years. There are no other gaps.
- The universe covers three groups:
  - **Cash and bonds:** BIL (1–3 month T-bills, 1.4% vol), CEMB (EM corporate bonds, 4.8% vol).
  - **Broad, growth and sector equity:** SPY, VUG, QQQM, XLY, FTEC, SOXX, KOMP (17–37% vol).
  - **Regional equity and gold:** FLIN (India), FLCH (China), IAUM (gold).

| Ticker | Ann. mean | Ann. vol | t-stat of mean |
|---|---|---|---|
| BIL | −0.0% | 1.4% | −0.01 |
| CEMB | 1.5% | 4.8% | 0.43 |
| FLIN | 15.3% | 14.6% | 1.47 |
| IAUM | 23.9% | 15.2% | **2.21** |
| SPY | 19.1% | 16.5% | 1.63 |
| VUG | 26.5% | 21.0% | 1.79 |
| QQQM | 25.4% | 21.2% | 1.69 |
| XLY | 21.5% | 21.9% | 1.38 |
| KOMP | 13.4% | 23.2% | 0.81 |
| FTEC | 26.5% | 25.2% | 1.49 |
| FLCH | 11.2% | 29.6% | 0.54 |
| SOXX | 28.0% | 37.2% | 1.06 |

## What the data tells us about modelling

1. **Means are not reliable.** Only IAUM's mean is significantly different from zero at 5%. Two years of a strong bull market for tech and gold produce annualised means of 20–28% that should not be extrapolated. This motivated the (failed) mean shrinkage in ADR 0006 and the box-constraint approach in ADR 0007.
2. **Volatilities span almost 30×** (BIL 1.4% vs SOXX 37%). A covariance estimator that pulls variances toward the average distorts the cash sleeve. This is the reason for the revision in ADR 0005.
3. **Many exact zeros in BIL (71) and CEMB (24).** These are real flat days for a T-bill or illiquid bond ETF, not missing data, so they are kept (ADR 0008).
4. **T/N ≈ 42.** The covariance is estimable. Ledoit-Wolf picks a small shrinkage intensity (≈ 0.05) on the correlations.

## How the model behaves on it (`max_weight = 0.15`)

| risk_level | Exp. return | Volatility | Portfolio (main weights) |
|---|---|---|---|
| 0.05 | infeasible | n/a | 422, `min_risk_level = 0.0933` |
| 0.10 | 15.8% | 10.0% | QQQM, VUG, IAUM, FLIN, BIL, CEMB 15% each, SPY 10% |
| 0.12 | 18.5% | 12.0% | SPY, QQQM, VUG, IAUM, FLIN, BIL 15% each, XLY 6%, FTEC 2%, CEMB 2% |
| 0.15 | 21.9% | 15.0% | SPY, QQQM, VUG, IAUM, FLIN 15% each, FTEC 11%, XLY 11%, BIL 3% |
| 0.18 | 23.9% | 18.0% | FTEC, QQQM, VUG, IAUM, XLY 15% each, SOXX 10%, FLIN 8%, SPY 7% |
| ≥ 0.20 (incl. 1.0) | 24.7% | 19.6% | FTEC, QQQM, SOXX, VUG, IAUM, XLY 15% each, SPY 10% |

Reading the frontier:

- **Minimum attainable volatility is 9.33%.** With a 15% cap per asset, at most 30% can go into BIL + CEMB. The remaining 70% must be in assets with ≥ 14.6% vol. So the 15% cap, not the data, sets the risk floor.
- **The cap binds up to ≈ 19.6%.** Above that, the 15% per-asset limit stops the optimiser from taking more risk, and the answer stops changing. This is the case for the exercise's example (`risk_level=1.0`).
- **Lower risk replaces tech and semis with cash, bonds and India.** Gold (IAUM) stays at the cap at every level: it has a high historical return and low correlation with equities. This is the "error maximisation" risk that ADR 0007 discusses: the box constraint limits it to 15%.

## Example responses

```bash
curl -X POST http://localhost:8000/optimize-portfolio \
  -F "file=@data/returns.csv" -F "risk_level=1.0" -F "max_weight=0.15"
```

```json
{"optimal_portfolio":{"FTEC US Equity":0.15,"QQQM US Equity":0.15,"SOXX US Equity":0.15,"VUG US Equity":0.15,"IAUM US Equity":0.15,"XLY US Equity":0.15,"SPY US Equity":0.1}}
```

`risk_level=0.12`:

```json
{"optimal_portfolio":{"SPY US Equity":0.15,"QQQM US Equity":0.15,"VUG US Equity":0.15,"IAUM US Equity":0.15,"FLIN US Equity":0.15,"BIL US Equity":0.15,"XLY US Equity":0.064249,"FTEC US Equity":0.019544,"CEMB US Equity":0.016207}}
```

`risk_level=0.05`:

```json
{"detail":{"error":"No portfolio satisfies risk_level=0.05. Minimum attainable annualised volatility is 0.0933.","min_risk_level":0.093322}}
```
