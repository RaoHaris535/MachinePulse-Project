# 01 - Project Overview

## 1. Project name and identity

- **Name:** MachinePulse (from `pyproject.toml` project name `machinepulse`, README title)
- **Version (package):** `0.2.0` (`pyproject.toml`)
- **Repository:** https://github.com/RaoHaris535/MachinePulse-Project
- **Live API:** https://machinepulse-api.onrender.com
- **Live dashboard:** https://machinepulse-project.vercel.app

## 2. Original idea / problem statement

**Simple words:** Trains and metro systems use an air compressor (Air Production Unit / APU). If the compressor starts behaving abnormally, it can fail and cause downtime or safety issues. MachinePulse uses sensor data from that compressor to detect abnormal behavior and estimate failure-warning risk.

**Technical problem statement:** Build a reproducible MLOps system that ingests MetroPT-3 multivariate time-series sensor data, validates and preprocesses it, trains/evaluates ML models for anomaly/failure-warning detection, serves predictions through an API, visualizes them in a dashboard, and supports monitoring/retraining workflows.

Evidence: `README.md`, `CONTRIBUTOR_CONTEXT.md`, `configs/data.yaml`, `src/machinepulse/data/*`, `src/machinepulse/models/*`, `src/machinepulse/api/*`.

## 3. Motivation

- Real industrial machines produce sensor streams continuously; manual monitoring is hard.
- Failures are rare but costly (class imbalance / rare events).
- A model is only useful if it can be reproduced, deployed, monitored, and explained — this is why MLOps is included.

## 4. What problem it solves

- Detects when a 1-hour window of compressor sensor readings looks **anomalous** (LSTM Autoencoder).
- Estimates whether that window looks like a **failure-warning period** (Logistic Regression).
- Provides a usable interface (API + dashboard) so a user can submit sensor windows and see results.
- Makes the ML lifecycle reproducible (DVC + configs + locked deps + MLflow tracking).

## 5. Target users

- **University evaluators / students:** understand and defend an end-to-end MLOps project.
- **Maintenance/operations engineer (conceptual user):** monitor compressor health and investigate warnings.
- **Developer/MLOps engineer:** run pipeline, deploy service, monitor drift, retrain.

## 6. Main objectives

Confirmed by code/docs:
1. Reproducible data ingestion/validation from official MetroPT-3 source (`src/machinepulse/data/ingest.py`, `validate.py`).
2. Chronological preprocessing and leakage-aware splitting (`preprocess.py`).
3. Two-model comparison: Logistic Regression baseline vs LSTM Autoencoder (`models/baseline.py`, `models/lstm_autoencoder.py`).
4. Remote experiment tracking + model registration (`tracking.py`, MLflow/DagsHub config).
5. Reproducible pipeline with DVC (`dvc.yaml`, `dvc.lock`).
6. Production inference API (`api/app.py`, `api/inference.py`).
7. Monitoring (Prometheus metrics + drift PSI) (`api/app.py`, `monitoring/drift.py`).
8. Containerized/cloud deployment (Dockerfile, docker-compose, render.yaml, vercel.json).
9. CI/CD and retraining workflow (`.github/workflows/*.yml`).

## 7. Technology stack (actual)

| Area | Technology | Evidence |
|---|---|---|
| Language | Python 3.11 (`.python-version`, `pyproject.toml`) | project config |
| Package/env | `uv`, `pyproject.toml`, `uv.lock` | setup/docs |
| Data/ML | pandas, numpy, scikit-learn, torch, joblib | pyproject/deps |
| API | FastAPI, Pydantic, Uvicorn | `api/app.py`, deps |
| Monitoring | prometheus-client, Grafana/Prometheus configs | `api/app.py`, `monitoring/` |
| Data/model versioning | DVC (`dvc[s3]`), `dvc.yaml`, `dvc.lock` | DVC files |
| Experiment tracking | MLflow + DagsHub | `tracking.py`, configs |
| Frontend | Static HTML/CSS/JS | `frontend/` |
| Containerization | Docker, Docker Compose | `Dockerfile`, `docker-compose.yml` |
| CI/CD | GitHub Actions | `.github/workflows/ci-cd.yml`, `retrain.yml` |
| Cloud | Render (API), Vercel (frontend) | `render.yaml`, `vercel.json` |
| Tests | pytest | `tests/` |

## 8. Repository structure (important folders)

```text
MachinePulse_Project/
├── .github/workflows/      # CI/CD and retraining automation
├── configs/                # YAML configs + reference drift profile
├── data/                   # DVC-managed data placeholder locally (.gitkeep)
├── docs/submission/        # Phase 1/2 reports and evidence
├── examples/               # sample predict request JSON
├── frontend/               # static dashboard (Vercel)
├── models/                 # DVC-managed model artifacts placeholder locally
├── monitoring/             # Prometheus + Grafana provisioning
├── reports/                # DVC-managed metrics/figures placeholders locally
├── scripts/                # entrypoint/report/build helpers
├── src/machinepulse/       # main Python package (data/models/api/monitoring)
├── tests/                  # pytest test suite
├── dvc.yaml / dvc.lock     # pipeline definition + locked reproducible state
├── Dockerfile / docker-compose.yml
├── render.yaml / vercel.json
└── pyproject.toml / uv.lock / requirements.txt
```

## 9. How components communicate

- **Frontend -> API:** browser JS (`frontend/app.js`) calls `/health`, `/model`, `/predict`, `/predict/failure` using `fetch()`.
- **API -> Model artifacts:** `InferenceEngine` loads LSTM checkpoint + scaler + reference profile; `FailureClassifier` loads baseline joblib (`api/inference.py`).
- **API -> Drift monitor:** scaled inference values are fed into `DriftMonitor` (`monitoring/drift.py`).
- **API -> Prometheus:** `/metrics` exposes metrics from in-process Prometheus registry.
- **Prometheus -> Grafana:** Prometheus scrapes API; Grafana dashboards query Prometheus (`monitoring/*`).
- **CI/CD -> GHCR/Deploy hooks:** GitHub Actions builds/tests/publishes and can trigger deploy hooks.
- **Render startup -> DagsHub DVC remote:** container entrypoint restores locked artifacts via `python -m machinepulse.artifacts` when missing.

## 10. How to run locally (quick)

```bash
git clone https://github.com/RaoHaris535/MachinePulse-Project.git MachinePulse_Project
cd MachinePulse_Project
uv python install 3.11
uv sync --group dev
cp .env.example .env
```

For full pipeline reproduction (needs DagsHub/DVC access + data pull): `dvc pull` then `dvc repro`.
For local serving stack (after artifacts available): `docker compose up --build`.

(Full commands and troubleshooting are in `09_FIRST_TIME_SETUP.md`.)

## 11. What to remember for evaluation

- MachinePulse is a **predictive maintenance MLOps** project, not just a notebook model.
- It uses **MetroPT-3** compressor sensor data (train APU, not car engine).
- Two models: **Logistic Regression** (failure warning, tabular rows) and **LSTM Autoencoder** (anomaly, 12x15 windows).
- Input to served LSTM: **12 timesteps x 15 features** = 1 hour of 5-minute readings.
- DVC makes data/pipeline reproducible; MLflow tracks experiments; Git tracks code.
