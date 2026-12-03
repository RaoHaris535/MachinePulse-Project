# MachinePulse Phase 2 demonstration guide

Use this order for a short 5-7 minute demonstration.

## 1. Show the repository and CI/CD

1. Open the public GitHub repository:
   https://github.com/RaoHaris535/MachinePulse-Project
2. Briefly show `README.md`, `dvc.yaml`, `Dockerfile`, `docker-compose.yml`,
   `.github/workflows/ci-cd.yml`, and `.github/workflows/retrain.yml`.
3. Open the Actions tab and show the latest successful `CI/CD` run. Point out
   the `Lint and test`, `Build and publish image`, and `Trigger cloud deployment`
   jobs.

## 2. Show the deployed API

1. Open https://machinepulse-api.onrender.com/health and show that the service
   is healthy and `model_ready` is true. The free Render service may need about
   50 seconds to wake up after inactivity.
2. Open https://machinepulse-api.onrender.com/docs and show the `/health`,
   `/model`, `/predict`, `/predict/failure`, and `/retrain` endpoints.
3. Open `/model` from Swagger and execute it. Explain that the input shape is
   12 time steps by 15 sensor features and that the model version is 1.

## 3. Show the live dashboard and inference

1. Open https://machinepulse-project.vercel.app.
2. Wait until the top badge says `API ONLINE`.
3. Click **Run live prediction**.
4. Show the three sensor traces and the returned LSTM anomaly decision,
   reconstruction error, Logistic Regression failure decision, risk,
   thresholds, request IDs, latency, and drift status. The versioned sample is
   sent to both models.

## 4. Show the local Docker stack

From the project directory, run:

```bash
docker compose up -d
docker compose ps
```

Then open:

- Dashboard: http://localhost:8080
- API documentation: http://localhost:8000/docs
- Prometheus: http://localhost:9090
- Grafana: http://localhost:3000

Grafana permits anonymous viewer access. If a login is requested, use username
`admin` and password `machinepulse`. Open the provisioned MachinePulse dashboard
and show model readiness, request rate, p95 latency, anomaly decisions, anomaly
score distribution, failure classifications, maximum PSI, and drifted-feature
count.

Run several predictions from the local dashboard so the monitoring graphs have
fresh data. When finished, stop the containers without removing them:

```bash
docker compose stop
```

## 5. Show Phase 1 reproducibility and tracking

1. Open the DagsHub MLflow page and show the baseline and LSTM runs plus the
   registered model in Staging:
   https://dagshub.com/RaoHaris535/MachinePulse-Project.mlflow
2. In the terminal, show the DVC pipeline and synchronization status:

```bash
dvc dag
dvc status
dvc status -c
```

Explain that `dvc repro` reproduces the full data and training pipeline, but it
does not need to be run during the presentation because training takes longer.

## Expected final points to mention

- Raw data and model weights are excluded from Git.
- DVC versions data and model artifacts on DagsHub.
- MLflow tracks experiments and stores the registered LSTM model.
- FastAPI provides anomaly and failure inference, health, model information,
  and metrics.
- Docker Compose starts the API, frontend, Prometheus, and Grafana together.
- GitHub Actions runs tests and builds/publishes the container on every push.
- Render hosts the API and Vercel hosts the dashboard.
- Prometheus, Grafana, logs, and PSI provide service and drift monitoring.
- Manual, scheduled, and API-triggered retraining hooks are included.
