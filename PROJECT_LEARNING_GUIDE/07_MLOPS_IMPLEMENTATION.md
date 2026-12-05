# 07 - MLOps Implementation

This project is an MLOps project because it goes beyond model training: it versions data/pipeline, tracks experiments, serves models via API, packages with Docker, monitors behavior, and automates CI/CD/retraining.

## MLOps practices table

| MLOps Practice | Implemented? | Tool/Method Used | Implementation File(s) | Purpose |
|---|---|---|---|---|
| Code version control | Yes | Git + GitHub | `.git/`, repo history, README | track code changes and collaboration |
| Data versioning | Yes | DVC + DagsHub remote | `dvc.yaml`, `dvc.lock`, `.dvc/config` | version data/models/reports without storing in Git |
| Pipeline automation/reproducibility | Yes | DVC stages | `dvc.yaml`, `dvc.lock` | rerun full ML lifecycle reproducibly |
| Experiment tracking | Yes | MLflow (DagsHub hosted) | `src/machinepulse/tracking.py`, `configs/tracking.yaml`, model scripts | log params/metrics/artifacts/runs |
| Model registry/versioning | Yes (for LSTM) | MLflow Model Registry | `models/lstm_autoencoder.py` (`_register_staging_model`) | register LSTM version/stage |
| Config management | Yes | YAML configs | `configs/*.yaml`, `config.py` | change params without code edits |
| Dependency/environment management | Yes | uv + pyproject + uv.lock + requirements.txt | `pyproject.toml`, `uv.lock`, `requirements.txt`, `.python-version` | reproducible installs |
| Data validation | Yes | custom validation stage | `data/validate.py`, `configs/data.yaml`, `dvc.yaml` | block bad data before training |
| Model serialization | Yes | joblib / torch checkpoint | `baseline.py`, `lstm_autoencoder.py`, `inference.py` | save/load trained models |
| Model serving (deployment/inference) | Yes | FastAPI + Uvicorn | `api/app.py`, `api/schemas.py`, `api/inference.py` | real-time prediction service |
| Containerization | Yes | Docker + Docker Compose | `Dockerfile`, `docker-compose.yml`, entrypoint | portable runtime |
| CI/CD | Yes | GitHub Actions | `.github/workflows/ci-cd.yml` | automated lint/test/build/publish/deploy |
| Monitoring (service/model) | Yes | Prometheus metrics + Grafana | `api/app.py`, `monitoring/*` | observe latency/errors/predictions/drift |
| Drift detection | Yes (basic PSI) | custom PSI monitor | `monitoring/drift.py`, `configs/reference_profile.json` | detect input distribution shift |
| Logging | Yes | structured JSON logs | `api/app.py` (`_structured_log`) | debug/audit requests and predictions |
| Automated retraining trigger | Partial/Yes | webhook endpoint + GitHub Actions workflow | `api/app.py` `/retrain`, `.github/workflows/retrain.yml` | trigger retraining pipeline |
| Cloud deployment | Yes | Render + Vercel | `render.yaml`, `vercel.json` | public API and dashboard |
| Tests | Yes | pytest + JS syntax check | `tests/`, CI workflow | catch regressions |
| Infrastructure as code/config | Partial | Docker/Compose/Render/Vercel/Grafana provisioning | infra files | reproducible deployment/setup |
| Production data/store orchestration | No (not full) | N/A | - | no feature store / message queue / scheduler platform |
| Automated model approval gate | Partial | registry staging transition exists | `lstm_autoencoder.py` | stage set, but no full promotion policy |

## Key practices explained

### 1. DVC (data/pipeline versioning)
- **What:** versions large data/models and defines pipeline stages.
- **Why:** Git is bad for large binaries; DVC tracks them via hashes/remote.
- **How here:** `dvc.yaml` stages + `dvc.lock` hashes; remote in `.dvc/config` (DagsHub S3-compatible).
- **Demo:** `dvc dag`, `dvc status`, `dvc repro`.

### 2. MLflow tracking
- **What:** logs experiments (params/metrics/artifacts).
- **Why:** compare runs and keep evidence.
- **How here:** `tracking.py` configures DagsHub MLflow; baseline/lstm scripts log runs; LSTM registers model.
- **Demo:** DagsHub MLflow links in README.

### 3. Model serving
- **What:** exposes model inference over HTTP.
- **How here:** FastAPI endpoints `/predict` and `/predict/failure`.
- **Why:** turns model into usable service.

### 4. CI/CD
- **What:** automatic checks/build/deploy on code changes.
- **How here:** GitHub Actions runs Ruff, pytest, JS check, Docker build, publishes GHCR image, triggers deploy hooks.
- **Why:** prevents broken deployments and enforces quality.

### 5. Monitoring and drift
- **What:** observe service health and input distribution changes.
- **How here:** Prometheus counters/histograms/gauges in `api/app.py`; PSI in `monitoring/drift.py` using `configs/reference_profile.json`.
- **Why:** model performance can degrade when live data changes.

### 6. Retraining trigger
- **How here:** protected `POST /retrain` calls GitHub repository_dispatch; workflow runs DVC/MLflow retraining path.
- **Important safety:** requires secret key/token; do not call forcefully as a demo.

## Missing / improvable MLOps practices

- No automated data drift alerting channel (Slack/email/PagerDuty).
- No full canary/shadow deployment or automated rollback.
- No feature store.
- No scheduled model quality evaluation on labeled fresh data.
- No authentication/rate limiting for public predict endpoints (besides retrain key).
- No full model governance/approval workflow.
- Monitoring dashboard exists, but alert rules/SLOs can be expanded.

## How to demonstrate MLOps in evaluation

1. Show `dvc.yaml` + `dvc dag` + `dvc.lock`.
2. Show MLflow/DagsHub experiment and registered model.
3. Show FastAPI `/docs`, `/health`, `/model`, `/metrics`.
4. Show Docker Compose stack and Grafana dashboard.
5. Show GitHub Actions workflow files and passing run evidence.
6. Show `reference_profile.json` and explain PSI drift.
