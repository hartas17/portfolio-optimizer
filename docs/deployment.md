# Deployment

How the public instance for the review is deployed and operated. The decision record is [ADR 0011](adr/0011-deploy-on-railway.md); the production architecture proposal is [architecture.md](architecture.md).

## Live service

| | |
|---|---|
| Base URL | <https://portfolio-optimizer-production-0278b2af.up.railway.app> |
| Endpoint | `POST /optimize-portfolio` (multipart/form-data) |
| Health | `GET /health` → `{"status":"ok"}` |
| Interactive docs | `/docs` (Swagger UI) |
| Platform | Railway, service `portfolio-optimizer`, environment `production` |
| Source | GitHub `hartas17/portfolio-optimizer`, branch `main`, auto-deploy on push |
| Build | `Dockerfile` (python 3.12-slim + uv), configured in `railway.json` |
| Port | Railway sets `PORT=8080`; the container listens on `$PORT` |

## Verified after deploy (2026-12-14)

| Request | Result |
|---|---|
| `GET /health` | 200, ~0.5 s |
| Exercise example: `risk_level=1.0`, `max_weight=0.15` | 200, ~1 s. Seven assets at or near the 15% cap (FTEC, QQQM, SOXX, VUG, IAUM, XLY at 0.15; SPY 0.10) |
| `risk_level=0.12`, `max_weight=0.25` | 200. VUG, IAUM, FLIN 0.25; QQQM 0.168; BIL 0.082 |
| `risk_level=0.05`, `max_weight=0.25` | 422 with `min_risk_level=0.0615` |
| `GET /docs` | 200 |

Smoke test you can rerun:

```bash
URL=https://portfolio-optimizer-production-0278b2af.up.railway.app
curl -s $URL/health
curl -s -X POST $URL/optimize-portfolio \
  -H "Content-Type: multipart/form-data" \
  -F "file=@data/returns.csv" -F "risk_level=1.0" -F "max_weight=0.15"
```

## Redeploying

Push to `main`; Railway builds the Dockerfile and swaps the instance once `/health` answers. Manual alternative with the Railway CLI, after linking **this** service (check with `railway status` that the service is `portfolio-optimizer` before uploading):

```bash
railway link   # project with the portfolio-optimizer service, environment production
railway status # must show Service: portfolio-optimizer
railway up
railway logs
```

## Git account

The repository belongs to the personal account `hartas17`. The remote uses an SSH host alias so pushes never go through whichever `gh` account happens to be active:

```bash
git remote set-url origin git@github-personal:hartas17/portfolio-optimizer.git
ssh -T git@github-personal   # "Hi hartas17!"
```

## Fallbacks

- **Render (free):** `render.yaml` Blueprint. Sleeps after 15 min idle, first request 30–60 s.
- **Google Cloud Run:** `gcloud run deploy portfolio-optimizer --source . --region us-central1 --allow-unauthenticated`.
