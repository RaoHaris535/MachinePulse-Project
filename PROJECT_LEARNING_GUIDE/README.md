# MachinePulse Project Learning Guide

This folder is a beginner-friendly but technically accurate guide to the **MachinePulse** project in this repository.

It was created by inspecting the actual source code, configs, workflows, Docker/deployment files, tests, frontend, and submission docs in this repo. It does **not** treat the README as the only source of truth.

## Important evidence note (read first)

Some generated artifacts are **not present in this local workspace checkout** because they are DVC-managed:

- `data/raw/` contains only `.gitkeep` locally
- `data/processed/` is not present locally
- `models/` contains only `.gitkeep` locally
- `reports/metrics/` and `reports/figures/` contain only `.gitkeep` locally

However, the repository still contains strong evidence for how they are produced:
- `dvc.yaml` and `dvc.lock` define the pipeline and locked outputs
- `configs/*.yaml` define dataset/model/tracking settings
- `src/machinepulse/` contains the actual implementation
- `README.md`, `CONTRIBUTOR_CONTEXT.md`, and `docs/submission/` contain reported results/evidence

Where a number comes from code/config/lock, this guide labels it as such. Where a metric/result comes from repository reports/README/submission context, it is cited. No dataset rows or metrics were invented.

## Recommended reading order

1. [01_PROJECT_OVERVIEW.md](01_PROJECT_OVERVIEW.md) - what the project is and why it exists
2. [02_SYSTEM_ARCHITECTURE.md](02_SYSTEM_ARCHITECTURE.md) - how all parts connect
3. [03_DATASET_DEEP_DIVE.md](03_DATASET_DEEP_DIVE.md) - MetroPT-3 data, labels, splits
4. [04_DATA_PREPROCESSING.md](04_DATA_PREPROCESSING.md) - cleaning, resampling, scaling, windows
5. [05_MACHINE_LEARNING_MODELS.md](05_MACHINE_LEARNING_MODELS.md) - both models explained deeply
6. [06_TRAINING_AND_EVALUATION.md](06_TRAINING_AND_EVALUATION.md) - training, metrics, actual results
7. [07_MLOPS_IMPLEMENTATION.md](07_MLOPS_IMPLEMENTATION.md) - DVC, MLflow, CI/CD, Docker, monitoring
8. [08_WEBSITE_USER_MANUAL.md](08_WEBSITE_USER_MANUAL.md) - how to demo/use the dashboard
9. [09_FIRST_TIME_SETUP.md](09_FIRST_TIME_SETUP.md) - run it locally step by step
10. [10_END_TO_END_WORKFLOW.md](10_END_TO_END_WORKFLOW.md) - one connected story
11. [11_EVALUATION_QUESTIONS_AND_ANSWERS.md](11_EVALUATION_QUESTIONS_AND_ANSWERS.md) - viva prep
12. [12_CODEBASE_REFERENCE.md](12_CODEBASE_REFERENCE.md) - important files/functions
13. [13_PROGRESSIVE_LEARNING_PLAN.md](13_PROGRESSIVE_LEARNING_PLAN.md) - study in levels with checkpoints
14. [14_PROJECT_PRESENTATION_SCRIPT.md](14_PROJECT_PRESENTATION_SCRIPT.md) - 2/5/10 minute scripts
15. [15_LIMITATIONS_AND_FUTURE_SCOPE.md](15_LIMITATIONS_AND_FUTURE_SCOPE.md) - honest limits and improvements

## Quick project facts (confirmed)

- **Project name:** MachinePulse (`pyproject.toml`, README)
- **Domain:** predictive maintenance / anomaly detection for a train air-production unit (APU) compressor
- **Dataset:** MetroPT-3 (UCI), configured source URL in `configs/data.yaml`
- **Models:** Logistic Regression baseline + LSTM Autoencoder main model
- **Serving:** FastAPI (`src/machinepulse/api/app.py`)
- **Frontend:** static HTML/CSS/JS dashboard (`frontend/`)
- **Pipeline:** DVC stages in `dvc.yaml`
- **Tracking:** MLflow + DagsHub (`configs/tracking.yaml`)
- **Deployment:** Docker Compose locally, Render API + Vercel frontend (`render.yaml`, `vercel.json`)
- **Monitoring:** Prometheus metrics + Grafana provisioning + PSI drift monitor

## Who this is for

- a student who needs to understand and defend the project
- a new contributor reading the codebase for the first time
- someone demoing the dashboard to an evaluator

Start with `01_PROJECT_OVERVIEW.md`.
