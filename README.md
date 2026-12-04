# MachinePulse

MachinePulse is an end-to-end predictive-maintenance system built on the
[MetroPT-3](https://archive.ics.uci.edu/dataset/791/metropt%2B3%2B) industrial
sensor dataset. Phase 1 establishes a reproducible DVC and MLflow training
pipeline. Phase 2 productionizes the registered model with a monitored FastAPI
service, Docker Compose stack, automated GitHub Actions delivery, a web
dashboard, and cloud deployment definitions for Render and Vercel.

The modeling workflow compares a Logistic Regression failure-window
baseline with a PyTorch LSTM Autoencoder for multivariate time-series anomaly
detection. Failure labels used for evaluation will be derived from the event
intervals published with the otherwise unlabeled dataset.

- **GitHub:** https://github.com/RaoHaris535/MachinePulse-Project
- **DagsHub repository:** https://dagshub.com/RaoHaris535/MachinePulse-Project
- **Remote MLflow:** https://dagshub.com/RaoHaris535/MachinePulse-Project.mlflow
- **Live API:** https://machinepulse-api.onrender.com
- **Interactive API docs:** https://machinepulse-api.onrender.com/docs
- **Live dashboard:** https://machinepulse-project.vercel.app

## Phase 1 scope

- Reproducible ingestion of MetroPT-3 from its official source
- Schema, missing-value, timestamp, and range validation
- Chronological preprocessing and train/validation/test splits
- Logistic Regression baseline and LSTM Autoencoder
- Evaluation using classification and anomaly-detection metrics
- Remote MLflow run tracking and model registration on DagsHub
- A named DVC pipeline reproducible with `dvc repro`

## Phase 2 scope

- FastAPI inference service with `/predict`, `/predict/failure`, `/health`, `/model`, and `/metrics`
- Input contracts for 12 x 15 sensor windows and Phase 1 preprocessing reuse
- Prometheus request, latency, anomaly-score, failure-risk, readiness, and drift metrics
- Rolling population-stability-index drift detection and structured JSON logs
- Protected retraining webhook plus manual, scheduled, and drift-triggered workflow
- Dockerfile and one-command Compose stack for API, UI, Prometheus, and Grafana
- GitHub Actions linting, tests, GHCR image publication, deployment hooks, and retraining
- Render Blueprint for the API and Vercel configuration for the dashboard

## Project status

The full Phase 1 pipeline and Phase 2 serving stack are implemented. The LSTM
Autoencoder is registered in MLflow Staging, all model/data artifacts remain in
DVC, the production container restores only the locked model and scaler, and
CI/CD publishes a versioned image to GitHub Container Registry. The complete
local stack has been verified with real inference and monitoring traffic.
The production Render API is healthy, and the Vercel dashboard has been
verified with a live model prediction.

## Prerequisites

- Git
- [`uv`](https://docs.astral.sh/uv/)
- Docker with Docker Compose v2
- A DagsHub account connected to this GitHub repository

Python 3.11 is used for compatibility across PyTorch, MLflow, and DVC.

## Setup

```bash
git clone https://github.com/RaoHaris535/MachinePulse-Project.git MachinePulse_Project
cd MachinePulse_Project
uv python install 3.11
uv sync --group dev
source .venv/bin/activate
cp .env.example .env
```

Never commit `.env` or an access token. Authenticate the DagsHub client, then
store DVC credentials only in the Git-ignored `.dvc/config.local` file:

```bash
dagshub login
dvc remote modify --local origin access_key_id YOUR_DAGSHUB_TOKEN
dvc remote modify --local origin secret_access_key YOUR_DAGSHUB_TOKEN
```

On a fresh clone, restore all versioned pipeline artifacts with:

```bash
dvc pull
```

Verify the environment:

```bash
python --version
python -c "import machinepulse; print(machinepulse.__version__)"
pytest
```

## Production quick start

Start the complete Phase 2 stack after `dvc pull` has restored the model and
scaler:

```bash
docker compose up --build
```

The local services are:

| Component | URL | Purpose |
|---|---|---|
| Operations dashboard | http://localhost:8080 | Health and live inference UI |
| FastAPI docs | http://localhost:8000/docs | Interactive API contract |
| Prometheus | http://localhost:9090 | Metrics queries and scrape health |
| Grafana | http://localhost:3000 | Provisioned MLOps dashboard |

Grafana uses `admin` / `machinepulse` for local development and enables
anonymous Viewer access. Do not reuse that development password in a public
deployment.

## Raw-data ingestion and validation

The ingestion command streams the official UCI ZIP archive, extracts only the
configured MetroPT-3 CSV, and records SHA-256 hashes in a deterministic source
manifest. Re-running it skips a verified local copy unless `--force` is used.

```bash
python -m machinepulse.data.ingest --config configs/data.yaml
python -m machinepulse.data.validate --config configs/data.yaml
```

Validation reads the large CSV in chunks and checks its schema, expected row
count, missing and non-numeric values, timestamp ordering, duplicate
timestamps, finite values, physical sensor ranges, and binary signal domains.
It writes `reports/metrics/data_validation.json` and exits non-zero when a
check fails.

These commands are the `ingest` and `validate` stages. Validation is a hard
dependency of preprocessing, so training cannot start when schema, null,
range, timestamp, or row-count checks fail.

## Preprocessing and sequences

The preprocessing stage aggregates the original 10-second observations into
5-minute intervals. It derives active-failure labels from the four published
MetroPT-3 failure windows and adds a one-hour pre-failure warning target. Data
is split chronologically so that training contains the first two incidents,
validation contains the third, and testing contains the fourth.

```bash
python -m machinepulse.data.preprocess --config configs/preprocess.yaml
python -m machinepulse.data.sequences --config configs/preprocess.yaml
```

The analog-feature scaler is fitted only on normal training rows. LSTM inputs
contain twelve 5-minute observations (one hour), never cross missing-time gaps,
and exclude every warning/failure window from autoencoder training data.

## Logistic Regression baseline

The class-balanced baseline trains on the tabular training split and selects a
decision threshold using validation F1. It reports accuracy, balanced accuracy,
precision, recall, specificity, F1, ROC-AUC, and average precision on validation
and test data.

```bash
python -m machinepulse.models.baseline \
  --config configs/models.yaml \
  --tracking-config configs/tracking.yaml
```

The run is logged to the remote `machinepulse-phase1` experiment on DagsHub,
including hyperparameters, metrics, the serialized scikit-learn model,
coefficients, confusion matrices, and ROC/precision-recall curves.

## LSTM Autoencoder main model

The main model learns to reconstruct normal one-hour sensor sequences. Mean
squared reconstruction error is used as the anomaly score, and its operating
threshold is selected using validation F1 before a single evaluation on the
held-out test period.

```bash
python -m machinepulse.models.lstm_autoencoder \
  --config configs/models.yaml \
  --tracking-config configs/tracking.yaml
```

Training and validation loss are logged for every epoch. Final metrics, model
weights, score distributions, confusion matrices, and ROC/precision-recall
curves are logged as artifacts. The resulting model version is registered as
`MachinePulse-LSTM-Autoencoder` and transitioned to Staging.

## Run the complete DVC pipeline

Run every required Phase 1 stage with one command:

```bash
dvc repro
```

DVC skips unchanged stages using `dvc.lock`. To deliberately execute every
stage again, use `dvc repro --force`. Inspect the pipeline and metrics with:

```bash
dvc dag
dvc metrics show
dvc status
dvc status -c
```

The pipeline order is:

```text
ingest -> validate -> preprocess -> baseline
                              \-> sequences -> lstm_autoencoder
```

Push DVC-managed data, models, figures, and metric reports to the configured
DagsHub remote after a successful run:

```bash
dvc push
```

## Inference API

The API loads both exact Phase 1 models and the analog-feature scaler. Raw
requests are scaled before inference; callers may explicitly send already
scaled values for controlled testing. Each instance must contain 12 consecutive
five-minute observations in the 15-feature order returned by `/model`.

Run the service without Docker:

```bash
uv run uvicorn machinepulse.api.app:app --host 0.0.0.0 --port 8000
curl http://localhost:8000/health
curl -H "Content-Type: application/json" \
  --data @examples/predict_request.json \
  http://localhost:8000/predict
curl -H "Content-Type: application/json" \
  --data @examples/predict_request.json \
  http://localhost:8000/predict/failure
```

`/predict` returns the reconstruction score, validation-selected threshold,
normal/anomaly decision, model identity, request ID, and current drift summary.
`/predict/failure` applies the Phase 1 Logistic Regression model to all twelve
five-minute rows and returns the maximum row probability as the one-hour
failure-warning risk, matching the training label's "any warning row" meaning.
`/health` reports readiness and drift health. `/metrics` exposes Prometheus text
format for automated scraping.

## Monitoring and retraining

The service records request counts, HTTP status codes, latency histograms,
anomaly decisions and score distributions, failure classifications and risk
distributions, both model readiness states, maximum feature PSI, and the number
of drifted features. Drift uses versioned training histograms from
`configs/reference_profile.json` and a bounded rolling inference sample. PSI at
or above 0.2 flags a feature.

Grafana provisioning in `monitoring/grafana/` creates the MachinePulse Service
and Model Health dashboard automatically. Application logs are structured JSON
and include request IDs, batch sizes, anomaly counts, latency, and drift state.

The retraining workflow in `.github/workflows/retrain.yml` supports:

- manual `workflow_dispatch` runs;
- monthly scheduled checks;
- `repository_dispatch` events from the protected `/retrain` API hook.

The workflow restores DVC data, runs `dvc repro --force lstm_autoencoder`, logs
and registers the new model through MLflow, pushes DVC outputs, and commits a
changed lockfile.

The Render Blueprint versions the repository-dispatch URL and declares the
dispatch token as a secret environment variable. Set `RETRAIN_WEBHOOK_TOKEN`
to a fine-grained GitHub token restricted to this repository with Contents
write permission; never place that token in Git or the submission ZIP.

## CI/CD and cloud deployment

Every push to `main` runs Ruff, all pytest tests, a frontend JavaScript syntax
check, and a clean Docker build. Successful images are published to
`ghcr.io/raoharis535/machinepulse-project` with `latest` and commit-SHA tags.
Render and Vercel deploy from the versioned `render.yaml` and `vercel.json`
configuration; optional deploy-hook secrets allow GitHub Actions to trigger
explicit redeployments.

The Render container intentionally excludes datasets and model weights. At
startup it reads the model/scaler hashes from `dvc.lock`, downloads only those
verified objects from the DagsHub S3-compatible DVC remote, checks every MD5,
and then starts Uvicorn as an unprivileged user.

## Phase 1 results

The held-out test period contains a later failure incident and exhibits strong
temporal distribution shift. The validation-selected operating thresholds are
therefore reported together with threshold-independent ranking metrics.

| Model | Test F1 | Test ROC-AUC | Test average precision |
|---|---:|---:|---:|
| Logistic Regression baseline | 0.0000 | 0.0249 | 0.0023 |
| LSTM Autoencoder | 0.0110 | 0.9825 | 0.2787 |

The LSTM substantially improves anomaly ranking, while its low fixed-threshold
F1 shows that calibration does not transfer cleanly between failure periods.
This is retained as an honest Phase 1 limitation rather than tuning on the
held-out test set.

## Phase 1 submission

- [Four-page implementation report](docs/submission/MachinePulse-Phase1-Report.pdf)
- [Submission evidence and direct tracking links](docs/submission/README.md)

## Phase 2 submission

- [Production architecture diagram](docs/submission/phase2/architecture.png)
- [Phase 2 evidence and implementation notes](docs/submission/phase2/README.md)
- [Four-page Phase 2 report](docs/submission/phase2/MachinePulse-Phase2-Report.pdf)
- [Short presentation and demonstration guide](docs/submission/phase2/DEMO_GUIDE.md)
- Live services: [Render API](https://machinepulse-api.onrender.com) and
  [Vercel dashboard](https://machinepulse-project.vercel.app)

## Repository structure

```text
MachinePulse_Project/
├── .github/workflows/   # CI/CD and automated retraining
├── configs/             # Versioned pipeline and model configuration
├── data/                # DVC-managed raw and processed data (not in Git)
├── frontend/            # Static Vercel operations dashboard
├── monitoring/          # Prometheus and provisioned Grafana configuration
├── models/              # Generated model files (not in Git)
├── reports/             # Generated metrics and figures
├── src/machinepulse/    # Application and ML pipeline source code
├── tests/               # Automated tests
├── Dockerfile           # Non-root production API image
├── docker-compose.yml   # API, UI, Prometheus, and Grafana stack
├── render.yaml          # Render cloud Blueprint
├── vercel.json          # Vercel static deployment configuration
├── dvc.yaml             # Named end-to-end pipeline stages
├── dvc.lock             # Reproducible dependency and output hashes
├── .env.example         # Safe environment-variable template
├── .gitignore
├── .python-version
└── pyproject.toml       # Dependencies and development-tool configuration
```

## Reproducibility policy

- Raw data, processed data, model weights, credentials, and local MLflow files
  are excluded from Git.
- Random seeds and pipeline parameters live in versioned configuration files.
- Data and generated pipeline outputs are tracked with DVC.
- Experiments and the registered model are stored on the remote DagsHub
  MLflow server.

## Team contributions

Every contributor should configure their own Git name and email and commit a
real, reviewable change. Commit history should reflect actual contributions;
credentials and generated datasets must never be committed.

New contributors should first read the complete
[contributor context and handoff](CONTRIBUTOR_CONTEXT.md), which documents the
current architecture, verified deployment state, workflow, safety rules, and
recommended contribution process.

## Dataset citation

Davari, N., Veloso, B., Ribeiro, R., and Gama, J. (2021). *MetroPT-3 Dataset*.
UCI Machine Learning Repository. https://doi.org/10.24432/C5VW3R
