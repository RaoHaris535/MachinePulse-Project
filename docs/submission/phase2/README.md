# MachinePulse Phase 2 submission evidence

## Project links

- GitHub: https://github.com/RaoHaris535/MachinePulse-Project
- DagsHub: https://dagshub.com/RaoHaris535/MachinePulse-Project
- MLflow: https://dagshub.com/RaoHaris535/MachinePulse-Project.mlflow
- Passing CI/CD run: https://github.com/RaoHaris535/MachinePulse-Project/actions/runs/47040472998
- Live Render API: https://machinepulse-api.onrender.com
- Interactive API docs: https://machinepulse-api.onrender.com/docs
- Live Vercel dashboard: https://machinepulse-project.vercel.app
- Demonstration steps: [DEMO_GUIDE.md](DEMO_GUIDE.md)

## Architecture

![MachinePulse production architecture](architecture.png)

## Verified evidence

| Evidence | What it demonstrates |
|---|---|
| [Passing GitHub Actions](evidence/github-actions.png) | Ruff, pytest, image build/push, and deployment job succeeded |
| [Docker Compose stack](evidence/docker-stack.png) | API, frontend, Prometheus, and Grafana are running; API is healthy |
| [Grafana monitoring](evidence/grafana-monitoring.png) | Readiness, request rate, p95 latency, anomaly scores, failure decisions, PSI, and drifted features |
| [Local operations UI](evidence/local-dashboard.png) | Dashboard shows sensor traces and compares anomaly and failure predictions |
| [FastAPI documentation](evidence/api-docs.png) | Deployed API contract includes health, model, prediction, and retraining |
| [Live Vercel dashboard](evidence/live-dashboard.png) | Public UI connected to Render and displaying a completed model prediction |
| [Live Render API docs](evidence/live-api-docs.png) | Public Swagger contract for the deployed production API |

## Implementation summary

The Phase 1 LSTM Autoencoder and fitted scaler remain DVC-managed. The
production image contains no data or weights; its startup command resolves the
directory hashes in `dvc.lock`, downloads only the required DagsHub objects,
verifies their MD5 hashes, and launches the FastAPI service as a non-root user.

The API accepts batches of 12 x 15 windows. `/predict` returns LSTM
reconstruction-error anomaly decisions, while `/predict/failure` returns the
maximum five-minute Logistic Regression failure probability in each one-hour
window. Prometheus exposes the service metrics plus anomaly-score and
failure-risk distributions. A rolling PSI monitor compares served values with
versioned training histograms and exposes both aggregate and per-feature drift.

GitHub Actions runs linting and 34 pytest tests, checks the frontend, publishes
the container to GHCR, and supports Render/Vercel deployment hooks. A second
workflow provides manual, scheduled, and API-dispatched DVC/MLflow retraining.

The Render deployment restored the locked model and scaler directly from the
DagsHub DVC remote. Its public `/health`, `/model`, `/predict`, and
`/predict/failure` routes were verified after deployment. The Vercel dashboard
then completed both requests and displayed model versions, sensor traces,
anomaly score, failure risk, thresholds, drift state, and both decisions.
