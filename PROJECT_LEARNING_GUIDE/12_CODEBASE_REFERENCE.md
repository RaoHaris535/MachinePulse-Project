# 12 - Codebase Reference

This is a practical map of the important files.

## Most important source files (quick list)

| File | Why it matters |
|---|---|
| `src/machinepulse/api/app.py` | FastAPI app, endpoints, metrics, drift wiring, retrain hook |
| `src/machinepulse/api/inference.py` | Loads artifacts and runs LSTM + Logistic Regression inference |
| `src/machinepulse/data/preprocess.py` | Labeling, chronological split, scaler fit, tabular artifacts |
| `src/machinepulse/data/validate.py` | Data-quality gate (schema/range/timestamp checks) |
| `src/machinepulse/models/lstm_autoencoder.py` | Main model training/eval/registration |
| `src/machinepulse/models/baseline.py` | Baseline training/eval/logging |
| `dvc.yaml` | End-to-end pipeline definition |
| `configs/preprocess.yaml` | Failure windows, split boundaries, features |
| `frontend/app.js` | Dashboard behavior and API integration |
| `docker-compose.yml` | Local full-stack run (API/UI/Prometheus/Grafana) |

## Source code reference

### `src/machinepulse/config.py`
- **Responsibility:** load YAML config.
- **Key function:** `load_yaml(path)` reads YAML mapping, raises if not mapping.
- **Used by:** ingest/validate/preprocess/sequences/baseline/lstm scripts.

### `src/machinepulse/data/ingest.py`
- **Responsibility:** download and extract MetroPT-3 dataset.
- **Key functions:** `sha256_file()`, `download_archive()`, `extract_zip_member()`, `ingest()`, `parse_args()`, `main()`.
- **Depends on:** `config.load_yaml`, requests, zipfile.
- **Outputs:** raw CSV + manifest.

### `src/machinepulse/data/validate.py`
- **Responsibility:** validate raw CSV before preprocessing.
- **Key functions:** `_validate_columns()`, `_normalize_binary_series()`, `_validate_timestamps()`, `validate()`.
- **Depends on:** pandas/numpy/config.
- **Outputs:** `reports/metrics/data_validation.json`; non-zero exit on failure.

### `src/machinepulse/data/preprocess.py`
- **Responsibility:** resample, label, split, scale, save tabular data.
- **Key functions:** `label_failure_windows()`, `assign_split()`, `_read_and_resample()`, `preprocess()`.
- **Depends on:** pandas/numpy/sklearn/joblib/config.
- **Outputs:** train/val/test parquet, scaler.joblib, metadata/report JSON.

### `src/machinepulse/data/sequences.py`
- **Responsibility:** create fixed-length windows for LSTM.
- **Key functions:** `valid_window_starts()`, `build_split_sequences()`, `build_sequences()`.
- **Depends on:** pandas/numpy/config.
- **Outputs:** `train/validation/test.npz`, sequences report.

### `src/machinepulse/models/evaluation.py`
- **Responsibility:** shared metric/threshold logic.
- **Key functions:** `select_f1_threshold()`, `binary_metrics()`, `flatten_numeric_metrics()`.
- **Used by:** baseline and LSTM.

### `src/machinepulse/models/architecture.py`
- **Responsibility:** PyTorch LSTM autoencoder architecture.
- **Key class:** `LSTMAutoencoder` (`__init__`, `forward`).
- **Used by:** training and inference.

### `src/machinepulse/models/baseline.py`
- **Responsibility:** train/evaluate/log Logistic Regression baseline.
- **Key functions:** `_load_split()`, `train_baseline()`, plot helpers, `main()`.
- **Depends on:** sklearn/joblib/mlflow/evaluation/config/tracking.
- **Outputs:** model joblib, metrics JSON, figures.

### `src/machinepulse/models/lstm_autoencoder.py`
- **Responsibility:** train/evaluate/register LSTM autoencoder.
- **Key functions:** `set_reproducible_seed()`, `fit_autoencoder()`, `reconstruction_scores()`, `train_lstm_autoencoder()`, `_register_staging_model()`.
- **Depends on:** torch/mlflow/evaluation/architecture/tracking.
- **Outputs:** model `.pt`, history JSON, metrics JSON, figures.

### `src/machinepulse/tracking.py`
- **Responsibility:** configure DagsHub + MLflow.
- **Key function:** `configure_tracking(config)`.
- **Used by:** model training scripts.

### `src/machinepulse/api/schemas.py`
- **Responsibility:** Pydantic API contracts.
- **Key models:** `PredictionRequest`, `PredictionResponse`, `FailurePredictionResponse`, `RetrainRequest`, etc.

### `src/machinepulse/api/inference.py`
- **Responsibility:** production model loading and inference.
- **Key classes:**
  - `FailureClassifier.from_artifact()/predict()` (max row probability per window)
  - `InferenceEngine.from_artifacts()/scale()/predict()` (scaler + LSTM reconstruction)
- **Depends on:** joblib, torch, numpy, saved artifacts.

### `src/machinepulse/api/app.py`
- **Responsibility:** FastAPI service.
- **Key pieces:** `Settings`, `ServiceMetrics`, `create_app()`, routes `/health`, `/model`, `/predict`, `/predict/failure`, `/metrics`, `/retrain`.
- **Depends on:** inference, drift monitor, Prometheus, requests.

### `src/machinepulse/monitoring/drift.py`
- **Responsibility:** PSI-based drift monitor.
- **Key functions/classes:** `population_stability_index()`, `DriftMonitor.from_path()/update()/summary()`.

### `src/machinepulse/artifacts.py`
- **Responsibility:** restore locked DVC artifacts from DagsHub S3.
- **Key functions:** `object_key()`, `locked_output()`, `restore_directory()`, `restore_targets()`, `main()`.
- **Used by:** container entrypoint.

## Frontend

### `frontend/index.html`
- Page structure, input controls, result cards, charts, feature guide.

### `frontend/app.js`
- Main UI logic.
- Key functions: `buildInputTable()`, `readWindowFromTable()`, `loadWindowToTable()`, `getPayload()`, `drawSampleCharts()`, `explainResult()`, `refreshHealth()`, prediction click handler.
- Calls API endpoints and renders results.

### `frontend/styles.css`
- Visual styling and responsive layout.

### `frontend/config.js`
- Sets default API URL (localhost vs deployed Render URL).

## Config / infra / ops

| File | Responsibility |
|---|---|
| `configs/data.yaml` | dataset source, validation rules, columns/ranges |
| `configs/preprocess.yaml` | resample, labels, split boundaries, failure events, sequence settings |
| `configs/models.yaml` | baseline/LSTM hyperparameters and paths |
| `configs/tracking.yaml` | MLflow/DagsHub experiment/model names |
| `configs/reference_profile.json` | training histogram profile for PSI drift |
| `dvc.yaml` | pipeline stages/commands/deps/outs |
| `dvc.lock` | locked hashes for reproducibility |
| `Dockerfile` | production container image |
| `docker-compose.yml` | local API+UI+Prometheus+Grafana stack |
| `scripts/container-entrypoint.sh` | restore artifacts then launch uvicorn |
| `render.yaml` | Render deployment blueprint |
| `vercel.json` | Vercel static frontend config |
| `.github/workflows/ci-cd.yml` | lint/test/build/publish/deploy |
| `.github/workflows/retrain.yml` | retraining workflow |
| `.env.example` | safe env var template |

## Tests (what they protect)

- `tests/test_api.py` - API contracts, metrics, shape validation.
- `tests/test_baseline.py`, `test_lstm_autoencoder.py` - model training artifacts/logic.
- `tests/test_preprocess.py`, `test_sequences.py`, `test_validate.py`, `test_ingest.py` - data pipeline correctness.
- `tests/test_drift.py` - PSI/drift monitor behavior.
- `tests/test_failure_classifier.py`, `test_inference`-related coverage in API/inference tests.
- `tests/test_pipeline.py`, `test_phase2_config.py`, `test_artifacts.py` - integration/config/deployment contracts.

## Dependency/communication map

```text
configs/*.yaml --> data/models scripts --> artifacts (data/models/reports)
artifacts --> api/inference.py --> api/app.py --> frontend/app.js
monitoring/drift.py + reference_profile.json --> api/app.py --> /metrics --> Prometheus --> Grafana
dvc.yaml/dvc.lock/.dvc/config --> reproducible pipeline/artifact restore
.github/workflows --> CI/CD + retraining
```
