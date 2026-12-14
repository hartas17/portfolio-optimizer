# 0011. Deploy the review instance on Railway

- Status: Accepted (supersedes the "Render" part of [0010](0010-packaging-deployment-ci.md); the Docker image and CI decisions of 0010 still hold)
- Date: 2026-12-14

## Context

ADR 0010 chose Render's free tier for the public review URL. When it was time to deploy, the author preferred Railway, where they already had an account and an existing project. Two constraints came up:

- Railway no longer has a permanent free tier for new projects: `railway init` failed with `Free plan resource provision limit exceeded` because the account's allowance was already used by another project.
- The repo belongs to the author's personal GitHub account (`hartas17`), and the machine also has a work account logged in to `gh`. Pushing over HTTPS used the active `gh` account and was rejected (403).

## Options considered

| Option | Pros | Cons |
|---|---|---|
| **Railway, new service inside the existing project, idle service stopped** | No extra cost, no cold starts, auto-deploy from GitHub, same Docker image | Shares a project with an unrelated service |
| Railway, new project on the Hobby plan | Clean separation | USD 5/month |
| Render free tier (`render.yaml` already in the repo) | Free | Sleeps after 15 min idle; first request takes 30–60 s |

## Decision

- Deploy as the service **`portfolio-optimizer`** inside the author's existing Railway project, environment `production`. An unused service in that project was stopped to stay within the plan's resources.
- Source: GitHub repo `hartas17/portfolio-optimizer`, branch `main`, built from the `Dockerfile` (the same image CI tests). Every push to `main` redeploys.
- Build and health settings are versioned in `railway.json` (Dockerfile builder, healthcheck on `/health`, restart on failure).
- Railway injects `PORT` (8080); the image already reads `$PORT`, so no code change was needed.
- Public domain: <https://portfolio-optimizer-production-0278b2af.up.railway.app>.
- Git remote uses the SSH host alias `github-personal` (`git@github-personal:hartas17/portfolio-optimizer.git`) so pushes always authenticate as the personal account, independent of the active `gh` account.

`render.yaml` is kept as a documented free fallback.

## Consequences

- No cold start: the instance stays up, so reviewers get sub-second answers.
- Running cost is covered by the existing Railway allowance; if it is exceeded the fallback is Render (`render.yaml`) or a Hobby plan.
- The deployment is tied to the author's personal Railway and GitHub accounts; see [../deployment.md](../deployment.md) for how to operate it.
