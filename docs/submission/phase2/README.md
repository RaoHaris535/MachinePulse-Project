# MachinePulse Phase 2 submission evidence

## Project links

- GitHub: https://github.com/RaoHaris535/MachinePulse-Project
- DagsHub: https://dagshub.com/RaoHaris535/MachinePulse-Project
- MLflow: https://dagshub.com/RaoHaris535/MachinePulse-Project.mlflow
- Passing CI/CD run: https://github.com/RaoHaris535/MachinePulse-Project/actions/runs/47028739741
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
| [Grafana monitoring](evidence/grafana-monitoring.png) | Readiness, request rate, p95 latency, decisions, PSI, and drifted features |
| [Local operations UI](evidence/local-dashboard.png) | Dashboard reads live health, model version, drift, and threshold |
| [FastAPI documentation](evidence/api-docs.png) | Deployed API contract includes health, model, prediction, and retraining |
| [Live Vercel dashboard](evidence/live-dashboard.png) | Public UI connected to Render and displaying a completed model prediction |
| [Live Render API docs](evidence/live-api-docs.png) | Public Swagger contract for the deployed production API |

## Implementation summary

The Phase 1 LSTM Autoencoder and fitted scaler remain DVC-managed. The
production image contains no data or weights; its startup command resolves the
directory hashes in `dvc.lock`, downloads only the required DagsHub objects,
verifies their MD5 hashes, and launches the FastAPI service as a non-root user.

The API accepts batches of 12 x 15 windows, returns reconstruction-error anomaly
decisions, and publishes Prometheus metrics. A rolling PSI monitor compares
served values with versioned training histograms and exposes both aggregate and
per-feature drift. Structured JSON logs provide request IDs, latency, anomaly
counts, and drift state.

GitHub Actions runs linting and 29 pytest tests, checks the frontend, publishes
the container to GHCR, and supports Render/Vercel deployment hooks. A second
workflow provides manual, scheduled, and API-dispatched DVC/MLflow retraining.

The Render deployment restored the locked model and scaler directly from the
DagsHub DVC remote. Its public `/health`, `/model`, and `/predict` routes were
verified after deployment. The Vercel dashboard then completed a real request
against that Render service and displayed model v1, the reconstruction score,
threshold, drift state, and anomaly decision.
