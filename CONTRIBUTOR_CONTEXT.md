# MachinePulse Contributor Context

This document is a complete handoff for a new contributor. Read it before
changing the repository. It explains what the project does, what has already
been implemented, how the pieces connect, what is currently deployed, and how
to make a real contribution without breaking reproducibility or exposing a
credential.

Last verified: **December 4, 2026 (Asia/Karachi)**

## 1. Current verified state

| Item | Current state |
|---|---|
| Completed implementation baseline | `e1f790e` - `ops: configure GitHub retraining dispatch` |
| DagsHub Git mirror at verification | `e1f790e` on `main` |
| Completed implementation history | 21 commits before this documentation handoff commit |
| Automated tests | 34 tests |
| Final implementation CI/CD run | Successful: `47043029102` |
| DVC pipeline | Up to date |
| DVC remote | Local cache and DagsHub remote `origin` are in sync |
| MLflow experiment | `machinepulse-phase1`, experiment ID `0`, four runs |
| MLflow run types | `logistic-regression-baseline` and `lstm-autoencoder-main` |
| Registered model | `MachinePulse-LSTM-Autoencoder`, version 1, `READY`, Staging |
| Render API | Healthy; LSTM and Logistic Regression models both ready |
| Vercel frontend | Live with dual-model predictions and sensor charts |
| Submission report | Four pages and updated for the dual-model system |
| Submission archive | 100 files, including this handoff; no raw data, weights, Git metadata, venv, or credentials |

Important links:

- GitHub: https://github.com/RaoHaris535/MachinePulse-Project
- DagsHub: https://dagshub.com/RaoHaris535/MachinePulse-Project
- MLflow: https://dagshub.com/RaoHaris535/MachinePulse-Project.mlflow
- Render API: https://machinepulse-api.onrender.com
- Swagger/OpenAPI: https://machinepulse-api.onrender.com/docs
- Vercel dashboard: https://machinepulse-project.vercel.app
- Latest final CI/CD run: https://github.com/RaoHaris535/MachinePulse-Project/actions/runs/47043029102

## 2. Project purpose

MachinePulse is an end-to-end predictive-maintenance MLOps project using the
UCI MetroPT-3 air-compressor time-series dataset. The system has two phases:

1. **Phase 1 - reproducible ML:** ingest and validate the dataset, preprocess
   it chronologically, train a baseline and main model, track experiments on
   remote MLflow, register the main model, and reproduce everything with DVC.
2. **Phase 2 - productionization:** serve both models through FastAPI,
   containerize the stack, automate CI/CD, deploy the API and dashboard, add
   Prometheus/Grafana monitoring, detect data drift, and provide a protected
   retraining hook.

The two serving models answer different questions:

- **LSTM Autoencoder:** "Does this one-hour sensor sequence look anomalous?"
- **Logistic Regression:** "How high is the predicted failure-warning risk in
  this one-hour window?"

## 3. Dataset and validation

Source: UCI MetroPT-3 dataset archive:

`https://archive.ics.uci.edu/static/public/791/metropt+3+dataset.zip`

The archive member used is `MetroPT3(AirCompressor).csv`. The downloaded raw
CSV is approximately 218 MB and contains about 1.5 million ten-second sensor
observations. It is deliberately not stored in Git.

The ingestion code:

- streams the official ZIP download;
- extracts only the configured CSV member;
- writes `data/raw/manifest.json` with deterministic SHA-256 information;
- skips a verified local download on later runs unless `--force` is used.

Validation is a hard training gate. It checks:

- required schema and exact column names;
- optional CSV index columns;
- row count between 1,500,000 and 1,520,000;
- timestamp parsing, ordering, and duplicates;
- missing, non-numeric, and non-finite values;
- physical ranges for pressure, temperature, and motor-current sensors;
- binary domains for digital signals.

The feature order used throughout training and serving is:

1. `TP2`
2. `TP3`
3. `H1`
4. `DV_pressure`
5. `Reservoirs`
6. `Oil_temperature`
7. `Motor_current`
8. `COMP`
9. `DV_eletric`
10. `Towers`
11. `MPG`
12. `LPS`
13. `Pressure_switch`
14. `Oil_level`
15. `Caudal_impulses`

The source column is `Towers`, with this exact capitalization. An early
validation failure caused by expecting `TOWERS` was fixed; do not reintroduce
that mismatch.

## 4. Preprocessing, labels, and splits

The raw ten-second observations are resampled into **five-minute intervals**.
Analog features are aggregated and scaled; digital signals remain binary.
The fitted scaler uses normal training rows only, preventing validation/test
leakage.

Published failure intervals are versioned in `configs/preprocess.yaml`:

| Event | Interval | Type |
|---|---|---|
| `failure_01` | 2020-04-18 00:00 to 23:59:59 | air leak |
| `failure_02` | 2020-05-29 23:30 to 2020-05-30 06:00 | air leak |
| `failure_03` | 2020-06-05 10:00 to 2020-06-07 14:30 | air leak |
| `failure_04` | 2020-07-15 14:30 to 19:00 | air leak |

The warning target covers the **60 minutes before a failure**. Chronological
splits are used rather than random splits:

- training ends on May 31, 2020;
- validation ends on June 30, 2020;
- the remaining period is held out for testing.

Sequence generation creates windows of 12 rows with a stride of one. Since
each row represents five minutes, every sequence covers one hour and has shape
`12 x 15`. Windows never cross a missing-time gap. LSTM training uses normal
windows only.

## 5. DVC pipeline and versioning

The named stages in `dvc.yaml` are:

```text
ingest -> validate -> preprocess -> baseline
                              \-> sequences -> lstm_autoencoder
```

Detailed stage responsibilities:

| Stage | Command | Main outputs |
|---|---|---|
| `ingest` | `python -m machinepulse.data.ingest --config configs/data.yaml` | `data/raw/` |
| `validate` | `python -m machinepulse.data.validate --config configs/data.yaml` | validation metrics |
| `preprocess` | `python -m machinepulse.data.preprocess --config configs/preprocess.yaml` | tabular splits and scaler |
| `sequences` | `python -m machinepulse.data.sequences --config configs/preprocess.yaml` | LSTM sequences |
| `baseline` | `python -m machinepulse.models.baseline ...` | baseline model, metrics, figures |
| `lstm_autoencoder` | `python -m machinepulse.models.lstm_autoencoder ...` | checkpoint, metrics, figures |

Useful commands:

```bash
dvc repro
dvc dag
dvc metrics show
dvc status
dvc status -c
dvc push
```

`dvc repro` normally skips unchanged stages according to `dvc.lock`. Use
`dvc repro --force` only when a full rerun is intentionally required. A full
training reproduction is much slower than unit tests and should not be run
merely to check a documentation change.

The DVC remote is named `origin` and uses DagsHub's S3-compatible endpoint.
Credentials belong only in `.dvc/config.local`, which is ignored by Git.

## 6. Phase 1 models

### 6.1 Logistic Regression baseline

Configuration highlights:

- scikit-learn Logistic Regression;
- all 15 tabular features;
- `class_weight: balanced`;
- `solver: liblinear`;
- `C: 1.0`;
- maximum 1,000 iterations;
- random seed 42;
- threshold selected on validation F1.

The baseline logs hyperparameters, classification metrics, coefficients,
confusion matrices, ROC curves, precision-recall curves, and the serialized
model to remote MLflow.

### 6.2 LSTM Autoencoder main model

Configuration highlights:

- PyTorch LSTM Autoencoder;
- input shape `12 x 15`;
- hidden size 32;
- latent size 16;
- one recurrent layer;
- batch size 256;
- up to 12 epochs;
- learning rate 0.001;
- weight decay 0.00001;
- early-stopping patience 3;
- CPU training with four threads;
- random seed 42.

The anomaly score is mean reconstruction error. Its decision threshold is
selected on validation F1. The model logs losses, classification/ranking
metrics, score distributions, plots, and the checkpoint to MLflow. Version 1
is registered in Staging.

### 6.3 Honest Phase 1 results

| Model | Test F1 | Test ROC-AUC | Test average precision |
|---|---:|---:|---:|
| Logistic Regression | 0.0000 | 0.0249 | 0.0023 |
| LSTM Autoencoder | 0.0110 | 0.9825 | 0.2787 |

The LSTM ranks anomalies well but its fixed validation threshold transfers
poorly to the later failure period. This temporal-shift limitation is
intentional and documented; do not tune on the held-out test period simply to
inflate F1.

Current serving thresholds:

- LSTM anomaly threshold: approximately `0.0344577581`;
- Logistic Regression failure threshold: approximately `0.9772018023`.

## 7. Remote MLflow and DagsHub

Tracking configuration is in `configs/tracking.yaml`:

- URI: `https://dagshub.com/RaoHaris535/MachinePulse-Project.mlflow`
- experiment: `machinepulse-phase1`
- baseline run name: `logistic-regression-baseline`
- main run name: `lstm-autoencoder-main`
- registered model: `MachinePulse-LSTM-Autoencoder`

The remote experiment currently contains four runs across the two run names.
The registered model is version 1, status `READY`, stage Staging.

Phase 2 did not retrain the models, so MLflow correctly remains on version 1.
Serving/API/frontend commits should not create artificial new MLflow runs.

## 8. FastAPI production service

Main application: `src/machinepulse/api/app.py`

API version: `2.1.0`

Endpoints:

| Method and route | Purpose |
|---|---|
| `GET /` | service index and links |
| `GET /health` | service, LSTM, failure-classifier, uptime, and drift readiness |
| `GET /model` | feature order, input shape, versions, thresholds, and aggregation rule |
| `POST /predict` | LSTM Autoencoder anomaly inference |
| `POST /predict/failure` | Logistic Regression failure-warning inference |
| `GET /metrics` | Prometheus metrics |
| `POST /retrain` | protected GitHub retraining dispatch |

Inference input contains one or more one-hour windows:

```json
{
  "instances": [
    [
      [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]
    ]
  ],
  "scaled": true
}
```

The real request must contain exactly 12 rows per instance, not the single row
shown above for brevity. Use `examples/predict_request.json` for a valid body.

`/predict` returns reconstruction score, anomaly threshold, label, model
identity, request ID, and drift summary.

`/predict/failure` applies the Phase 1 baseline to all 12 five-minute rows and
uses the **maximum row probability** as the one-hour risk. This matches the
training label meaning: a window is positive if any row is in the warning
period.

The deployed zero-window smoke sample has produced approximately:

- anomaly score `0.360477` and label `anomaly`;
- failure probability `0.094621` and label `normal`.

## 9. Monitoring and drift

The service publishes:

- HTTP request totals by method, endpoint, and status;
- endpoint latency histograms;
- anomaly decisions;
- anomaly-score histogram;
- failure-warning decisions;
- failure-risk histogram;
- both model-readiness gauges;
- maximum feature PSI;
- number of drifted features.

Drift uses committed training histograms in `configs/reference_profile.json`
and a bounded rolling inference sample. Population Stability Index at or above
0.2 flags a feature. Until 120 rows have been observed, drift status is
`insufficient_data`.

Structured JSON request logs contain request IDs, latency, batch information,
prediction counts, and drift state. Never log input credentials or environment
secret values.

Local Prometheus and Grafana configuration is under `monitoring/`. The
provisioned Grafana dashboard includes readiness, request rate, p95 latency,
prediction decisions, anomaly-score distribution, failure classifications,
maximum PSI, and drifted-feature count.

## 10. Frontend

The frontend is a static HTML/CSS/JavaScript application under `frontend/` and
is deployed on Vercel. It:

- checks `/health` and `/model`;
- displays service and both model readiness states;
- uses a real versioned scaled test sequence;
- sends the same sequence to `/predict` and `/predict/failure`;
- shows anomaly score/threshold and failure risk/threshold;
- shows both request IDs, latency, and drift state;
- draws SVG traces for TP2 pressure, oil temperature, and motor current.

The default public API base URL is configured in `frontend/config.js`.

## 11. Containers and local stack

The production `Dockerfile`:

- uses Python 3.11 slim;
- installs serving requirements with `uv`;
- runs as an unprivileged `machinepulse` user;
- does not bake raw data or model weights into the image;
- starts through `scripts/container-entrypoint.sh`.

The entrypoint reads hashes from `dvc.lock`, restores only the locked serving
artifacts from DagsHub, verifies them, and then starts Uvicorn. It restores:

- `models/lstm_autoencoder`;
- `models/baseline`;
- `data/processed/tabular` (including the fitted scaler).

Start the four-service local stack:

```bash
docker compose up --build
```

| Service | Local URL |
|---|---|
| Frontend | http://localhost:8080 |
| FastAPI/Swagger | http://localhost:8000/docs |
| Prometheus | http://localhost:9090 |
| Grafana | http://localhost:3000 |

Stop it without deleting volumes:

```bash
docker compose stop
```

Grafana's local development login is documented in `README.md`. It must never
be reused as a public production credential.

## 12. Cloud deployment

### Render

The API is a free-plan Docker web service in the Singapore region. It deploys
from `main`, checks `/health`, and may cold-start after inactivity. `render.yaml`
versions only safe configuration and declares secrets with `sync: false`.

Required private Render values include DagsHub artifact credentials and the
retraining dispatch token. They are configured in Render and must never be
copied into a source file, screenshot, report, chat, test fixture, or commit.

### Vercel

Vercel serves the static `frontend/` application. It calls the Render API over
CORS. `vercel.json` is committed; local `.vercel/` state is ignored and is not
part of the submission.

### GitHub Container Registry

Successful pushes to `main` publish:

- `ghcr.io/raoharis535/machinepulse-project:latest`;
- a commit-SHA image tag.

## 13. CI/CD and retraining automation

`.github/workflows/ci-cd.yml` runs on pushes and pull requests to `main`:

1. install Python 3.11 and locked dependencies;
2. run Ruff;
3. check `frontend/app.js` syntax;
4. run all 34 pytest tests;
5. build the Docker image;
6. publish images on pushes;
7. trigger deployment hooks when configured, otherwise rely on Git-connected
   deployment.

`.github/workflows/retrain.yml` supports:

- manual `workflow_dispatch`;
- repository dispatch type `machinepulse-retrain`;
- a monthly schedule at 02:30 UTC on the first day of each month.

The retraining workflow restores DVC data, forces reproduction of the LSTM
stage, logs/registers through MLflow, pushes DVC outputs, and commits a changed
`dvc.lock` when necessary. The web request process never performs training.

The `/retrain` endpoint requires a private API key and dispatch configuration.
Do not invoke it with `force=true` merely as a demonstration: it starts a real,
long-running training workflow and may update DVC artifacts.

## 14. Tests and quality commands

There are currently 34 tests across:

- API contracts and metrics;
- artifact restoration;
- baseline training outputs;
- drift calculations;
- evaluation and thresholds;
- failure-classifier aggregation;
- ingestion and validation;
- LSTM architecture, artifacts, and registration;
- Phase 2 configuration;
- DVC pipeline contracts;
- preprocessing and chronological splits;
- time-series sequence integrity.

Run the standard checks before every contribution:

```bash
uv sync --group dev
uv run ruff check .
uv run pytest -q
node --check frontend/app.js
docker compose config --quiet
git diff --check
```

For DVC-related changes also run:

```bash
dvc status
dvc status -c
```

Do not claim a change is complete when a relevant test was skipped.

## 15. Repository map

```text
MachinePulse_Project/
├── .github/workflows/       # CI/CD and retraining workflows
├── configs/                 # Data, preprocessing, model, tracking, drift configs
├── data/                    # DVC-managed; no raw/processed data in Git
├── docs/submission/         # Phase 1 and Phase 2 reports/evidence
├── examples/                # Valid API request example
├── frontend/                # Vercel static dashboard
├── models/                  # DVC-managed generated models; not in Git
├── monitoring/              # Prometheus and Grafana provisioning
├── reports/                 # DVC-managed metrics/figures
├── scripts/                 # Report, diagram, evidence, packaging, entrypoint tools
├── src/machinepulse/api/    # FastAPI schemas, application, inference
├── src/machinepulse/data/   # Ingestion, validation, preprocessing, sequences
├── src/machinepulse/models/ # Baseline, LSTM, evaluation, architecture
├── src/machinepulse/monitoring/ # Drift implementation
├── tests/                   # 34 automated tests
├── Dockerfile
├── docker-compose.yml
├── dvc.yaml
├── dvc.lock
├── render.yaml
├── vercel.json
├── requirements.txt
├── pyproject.toml
└── uv.lock
```

## 16. Submission artifacts

Phase 1:

- `docs/submission/MachinePulse-Phase1-Report.pdf`
- `docs/submission/README.md`

Phase 2:

- `docs/submission/phase2/MachinePulse-Phase2-Report.pdf`
- `docs/submission/phase2/architecture.png`
- `docs/submission/phase2/README.md`
- `docs/submission/phase2/DEMO_GUIDE.md`
- `docs/submission/phase2/evidence/`

Final archive:

`submissions/23L-0807_23L-0989_23L-0695_Phase2.zip`

Rebuild the archive only after all intended source/report changes are complete:

```bash
uv run python scripts/build_phase2_submission.py \
  --roll-numbers 23L-0807_23L-0989_23L-0695
```

The ZIP must exclude raw/processed data, weights, `.git/`, `.venv/`, `.env`,
`__pycache__/`, and local credentials.

## 17. Commit history and completed milestones

The repository intentionally uses multiple focused commits:

| Commit | Completed work |
|---|---|
| `49029a7` | initial repository |
| `adfc019` | project structure and tooling |
| `6c65992` | UCI ingestion and validation |
| `52c0c79` | temporal preprocessing and sequences |
| `3b08d50` | MLflow-tracked Logistic Regression baseline |
| `104c5c0` | registered LSTM Autoencoder |
| `4a66082` | DVC lock formatting cleanup |
| `6a5a750` | Phase 1 reproducibility hardening |
| `c5b0bdd` | Phase 1 evidence |
| `01d1810` | Phase 1 report |
| `15d0652` | monitored FastAPI inference service |
| `82b45fd` | Docker/Compose and monitoring stack |
| `d64499d` | Render and Vercel applications |
| `cfc6211` | CI/CD and retraining automation |
| `74e06cb` | Phase 2 architecture and evidence |
| `d9b729f` | cloud-deployment report |
| `448a241` | simplified student report and demo guide |
| `e7fd7b6` | failure-classification API and score metrics |
| `822410b` | sensor charts and dual-model frontend |
| `618094b` | updated deployment evidence |
| `e1f790e` | GitHub retraining dispatch configuration |

## 18. How a friend should contribute

The contribution must be real, reviewable, and attributable to the contributor.
Do not rewrite Git history or make an empty/artificial commit just to add a
name.

### Option A: contributor has direct repository access

```bash
git clone https://github.com/RaoHaris535/MachinePulse-Project.git
cd MachinePulse-Project
git config user.name "CONTRIBUTOR REAL NAME"
git config user.email "CONTRIBUTOR_GITHUB_EMAIL"
git switch -c contributor/short-task-name
uv sync --group dev
```

After implementing and testing:

```bash
git status
git diff --check
uv run ruff check .
uv run pytest -q
git add <only-the-files-for-this-task>
git diff --cached --check
git diff --cached --stat
git commit -m "type(scope): describe the real change"
git push -u origin contributor/short-task-name
```

Open a pull request to `main`. Merge only after CI passes.

### Option B: contributor does not have direct access

Fork the GitHub repository, clone the fork, create the same type of branch, push
to the fork, and open a pull request from the fork to this repository.

### Good contribution characteristics

- small enough to review;
- meaningful to the project;
- includes tests when behavior changes;
- updates documentation when a public contract changes;
- does not regenerate unrelated artifacts;
- does not alter Phase 1 results without an intentional experiment;
- passes CI before merging.

Possible useful contribution areas:

- additional API validation/batch tests;
- a safe readiness field showing whether retraining is configured, without
  exposing any secret;
- better frontend error/timeout messaging;
- an additional Grafana panel backed by an existing metric;
- accessibility improvements to the dashboard;
- Docker smoke-test automation;
- documentation corrections verified against actual behavior.

Discuss larger changes before starting. Avoid replacing the established model,
dataset, cloud providers, tracking server, or pipeline design immediately before
submission.

## 19. Git and security rules

Never commit:

- `.env`;
- `.dvc/config.local`;
- access tokens or API keys;
- Render/Vercel/DagsHub/GitHub credentials;
- raw or processed CSV/NumPy data;
- `.pt` or `.joblib` model artifacts;
- local MLflow storage;
- `.venv/`, `.git/`, caches, or `__pycache__/`;
- exported secret screenshots.

Before every commit:

```bash
git status --short
git diff --check
git diff --cached --check
```

If a secret is ever printed, committed, pasted into an issue, or captured in a
shareable screenshot, rotate/revoke it immediately. Do not merely delete the
visible line and continue using the same credential.

Do not use destructive Git commands such as `git reset --hard` or force-push
shared branches. Pull/rebase carefully and preserve other contributors' work.

## 20. Known limitations and operational notes

- Render's free instance may take roughly 50 seconds to wake after inactivity.
- A full `dvc repro --force` includes large-data processing and model training;
  it is not a quick smoke test.
- The held-out time period is distribution-shifted; fixed-threshold F1 is low
  even though LSTM ROC-AUC is strong.
- Drift remains `insufficient_data` until enough serving rows accumulate.
- A scheduled retraining job needs valid repository and DagsHub secrets at run
  time.
- The current model registry entry is version 1 in Staging; Phase 2 serving
  changes do not imply a new trained-model version.
- Reports intentionally contain screenshots and links but never secret values.
- If code/API/UI behavior changes after this handoff, update this context,
  `README.md`, affected tests, evidence, and the submission archive together.

## 21. Recommended first steps for the contributor

1. Read `README.md` and this file completely.
2. Open the live dashboard and API docs.
3. Inspect `dvc.yaml` to understand stage ownership.
4. Run the 34 tests before changing anything.
5. Select one small contribution and create a branch.
6. Add or update tests first when possible.
7. Run all quality checks.
8. Push the branch and open a pull request.
9. Wait for CI success before merging.
10. After merge, verify Render/Vercel only if the change affects deployment or
    the public interface.

This project is currently complete for both assignment phases. Contributions
should improve or harden the existing system rather than reopen completed scope
without a clear reason.
