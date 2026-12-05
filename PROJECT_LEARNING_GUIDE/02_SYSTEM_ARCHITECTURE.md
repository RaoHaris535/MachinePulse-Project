# 02 - System Architecture

## 1. High-level architecture (simple)

MachinePulse has 4 main parts:

1. **Data/ML pipeline (offline/training side)** - downloads MetroPT-3 data, validates it, preprocesses it, trains models, evaluates them, logs to MLflow, and versions outputs with DVC.
2. **Inference API (online/serving side)** - FastAPI loads saved model artifacts and answers prediction requests.
3. **Frontend dashboard (user side)** - static website where a user checks health and sends a sensor window for prediction.
4. **MLOps/operations** - Docker, CI/CD, deployment, Prometheus/Grafana monitoring, drift detection, retraining workflow.

## 2. Architecture diagram

```text
                           +-----------------------------+
                           |  UCI MetroPT-3 ZIP dataset  |
                           | (configs/data.yaml source)  |
                           +-------------+---------------+
                                         |
                                         v
+-----------------------------------------------------------------------------------+
|                           DVC PIPELINE (dvc.yaml)                                 |
|                                                                                   |
| ingest -> validate -> preprocess -> baseline (LogReg) --------------------+       |
|                  \-> sequences  -> lstm_autoencoder (PyTorch) ------------+|       |
|                                                                           ||       |
| Outputs (DVC-managed): data/raw, data/processed/tabular,                  ||       |
| data/processed/sequences, models/baseline, models/lstm_autoencoder,        ||       |
| reports/metrics, reports/figures                                          ||       |
+---------------------------------------------------------------------------||-------+
                                                                            ||
                                                                            vv
                                                    +-------------------------------+
                                                    |   MLflow / DagsHub tracking   |
                                                    | experiment + registered model |
                                                    +-------------------------------+

SERVING / PRODUCTION FLOW

   User Browser (Vercel/static frontend)
   frontend/index.html + app.js + config.js
              |
              | fetch() JSON
              v
   FastAPI app (src/machinepulse/api/app.py)
     |-- /health, /model
     |-- /predict        -> InferenceEngine (LSTM + scaler + profile)
     |-- /predict/failure-> FailureClassifier (LogReg joblib)
     |-- /metrics        -> Prometheus registry
     \-- /retrain        -> GitHub repository_dispatch (protected)
              |
              +--> loads artifacts from models/ and data/processed/tabular/
              +--> drift monitor uses configs/reference_profile.json
              +--> structured JSON logs to stdout

Monitoring
   Prometheus (monitoring/prometheus.yml) --scrapes /metrics--> FastAPI
   Grafana (monitoring/grafana/provisioning) --queries--> Prometheus

Deployment
   GitHub Actions CI/CD -> tests/build -> GHCR image -> Render/Vercel deploy hooks
   Render container startup -> restore locked DVC artifacts from DagsHub S3 -> uvicorn
```

## 3. Component responsibilities

### Frontend (`frontend/`)
- `index.html`: page structure (hero, input table/JSON, result cards, charts, feature guide).
- `app.js`: builds 12x15 input table, loads demo presets, validates payload, calls API endpoints, renders explanations/recommendations, draws SVG charts.
- `styles.css`: responsive styling.
- `config.js`: chooses API base URL (`localhost:8000` for local, Render URL for deployed).

### API (`src/machinepulse/api/`)
- `app.py`: creates FastAPI app, CORS, endpoints, metrics, logging, drift updates, retrain webhook.
- `schemas.py`: Pydantic request/response contracts.
- `inference.py`: loads artifacts and performs scaling + LSTM inference + baseline failure inference.

### ML/Data (`src/machinepulse/data/`, `src/machinepulse/models/`)
- `data/ingest.py`: download/extract/hash raw dataset.
- `data/validate.py`: schema/range/timestamp/data-quality gate.
- `data/preprocess.py`: resample, label, split, scale, save tabular artifacts.
- `data/sequences.py`: build fixed-length LSTM windows.
- `models/baseline.py`: train/evaluate/log Logistic Regression.
- `models/lstm_autoencoder.py`: train/evaluate/log/register LSTM Autoencoder.
- `models/architecture.py`: shared PyTorch model class.
- `models/evaluation.py`: threshold selection + metrics.

### MLOps / infra
- `dvc.yaml`/`dvc.lock`: reproducible pipeline and output hashes.
- `tracking.py` + `configs/tracking.yaml`: MLflow/DagsHub setup.
- `Dockerfile`: production image.
- `scripts/container-entrypoint.sh`: restore artifacts then start Uvicorn.
- `src/machinepulse/artifacts.py`: DVC-lock-based artifact restore from DagsHub S3.
- `docker-compose.yml`: API + frontend + Prometheus + Grafana.
- `.github/workflows/ci-cd.yml`: lint/test/build/publish/deploy.
- `.github/workflows/retrain.yml`: scheduled/manual/dispatch retraining.

## 4. End-to-end request flow (actual)

```text
User selects/edits 12x15 window in browser
  -> app.js builds JSON payload {instances:[12x15], scaled:true/false}
  -> POST /predict and POST /predict/failure (parallel fetch)
  -> FastAPI validates schema shape/type
  -> InferenceEngine.scale(): validates shape/finite values; scales analog cols if scaled=false
  -> LSTM forward pass -> MSE reconstruction score -> compare to threshold
  -> FailureClassifier.predict_proba() per row -> max row probability -> compare to threshold
  -> DriftMonitor.update(scaled_values) computes PSI summary
  -> API returns JSON (labels/scores/probabilities/request IDs/drift)
  -> app.js renders decision, bars, plain-language summary, recommendations
```

## 5. Why this architecture makes sense

- **Separation of concerns:** data pipeline, model code, API, UI, infra are separated.
- **Reproducibility:** configs + DVC lock + fixed seeds.
- **Production realism:** same trained artifacts are loaded by API; monitoring/drift included.
- **Safety:** no credentials in git; protected retrain endpoint; non-root container.

## 6. Local ports (docker-compose)

| Service | Port | URL |
|---|---:|---|
| Frontend (nginx) | 8080 | http://localhost:8080 |
| FastAPI | 8000 | http://localhost:8000 |
| Prometheus | 9090 | http://localhost:9090 |
| Grafana | 3000 | http://localhost:3000 |

Source: `docker-compose.yml`.
