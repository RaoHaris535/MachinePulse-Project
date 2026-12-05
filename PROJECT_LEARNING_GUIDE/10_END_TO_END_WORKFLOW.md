# 10 - End-to-End Workflow

## 1. The complete story (one connected flow)

### Problem
A metro/train APU compressor generates sensor data continuously. Failures are rare but costly. We need an early-warning/anomaly detection system that is reproducible and deployable.

### Data
Use MetroPT-3 sensor dataset (UCI). Ingest from official source, validate schema/ranges/timestamps, then preprocess into 5-minute rows and 1-hour windows.

### Models
- **Logistic Regression baseline:** predicts warning/failure risk from tabular rows.
- **LSTM Autoencoder:** learns normal 1-hour patterns and flags anomalies by reconstruction error.

### MLOps
Track experiments with MLflow on DagsHub, version data/pipeline with DVC, serve via FastAPI, monitor with Prometheus/Grafana + drift PSI, automate CI/CD and retraining with GitHub Actions, deploy API on Render and frontend on Vercel.

## 2. End-to-end technical flow

```text
UCI MetroPT-3 ZIP
  -> ingest (download/extract/hash)
  -> validate (schema/range/timestamp checks)
  -> preprocess (resample 10s->5min, label warning/failure, chronological split, scale)
  -> sequences (12x15 windows)
  -> train baseline (LogReg) + train LSTM autoencoder
  -> evaluate (F1/ROC-AUC/PR-AUC etc., threshold from validation)
  -> save artifacts (joblib/pt/json/plots)
  -> track/register (MLflow/DagsHub; LSTM registered)
  -> package/serve (FastAPI + Docker)
  -> monitor (Prometheus/Grafana/PSI drift)
  -> UI (Vercel frontend calls Render API)
  -> retrain trigger (protected /retrain -> GitHub Actions workflow)
```

## 3. How a user request becomes a prediction

1. User opens dashboard and selects/enters a 12x15 window.
2. Frontend sends JSON `{instances:[...], scaled:...}` to `/predict` and `/predict/failure`.
3. API validates shape and values.
4. API scales analog features if `scaled=false` using saved training scaler.
5. LSTM reconstructs window and computes reconstruction error score.
6. Logistic Regression computes row probabilities; API takes max probability in the 1-hour window.
7. Drift monitor updates rolling PSI stats.
8. API returns decisions + thresholds + IDs + drift.
9. Frontend shows plain-language result and recommended actions.

## 4. 2-minute explanation (short)

MachinePulse is a predictive-maintenance MLOps project built on the MetroPT-3 train air-compressor dataset. We ingest and validate sensor data, preprocess it into 5-minute readings and 1-hour windows, then train two models: a Logistic Regression baseline for failure-warning risk and an LSTM Autoencoder for anomaly detection. The models are served through a FastAPI backend and a web dashboard. We used DVC for data/pipeline versioning, MLflow on DagsHub for experiment tracking, Docker for packaging, Prometheus/Grafana for monitoring, and GitHub Actions plus Render/Vercel for CI/CD and deployment.

## 5. 5-minute explanation (technical)

The dataset comes from UCI (MetroPT-3) and contains multivariate compressor sensor readings. Ingestion downloads and hashes the official ZIP; validation checks schema, timestamp order, missing/non-numeric/infinite values, ranges, and binary domains. Preprocessing resamples 10-second readings to 5-minute intervals, derives warning/failure labels from published failure windows (60-minute warning horizon), performs chronological train/validation/test splits, and fits a StandardScaler on normal training rows only. Sequence generation builds 12x15 windows (1 hour) without crossing time gaps.

The baseline is a class-balanced Logistic Regression trained on tabular rows. The main model is a PyTorch LSTM Autoencoder trained on normal sequences; anomaly score is mean squared reconstruction error. Thresholds are selected on validation F1, then evaluated on a held-out later period. Results show strong LSTM ranking (ROC-AUC 0.9825) but poor fixed-threshold transfer (F1 0.0110), indicating temporal distribution shift.

For production, FastAPI loads both artifacts and exposes `/predict`, `/predict/failure`, `/health`, `/model`, `/metrics`, and protected `/retrain`. The frontend sends the same window to both endpoints and displays decisions. Monitoring includes Prometheus metrics and PSI-based drift monitoring using a saved reference profile. Docker Compose runs API/UI/Prometheus/Grafana locally; GitHub Actions handles lint/tests/build/publish and retraining workflow; Render hosts the API and Vercel hosts the frontend.

## 6. Simple explanation (non-technical)

We built a system that watches sensor readings from a train’s air compressor. It learns what normal behavior looks like and warns when the readings look unusual or risky. We also built a website where you can enter sensor values and see the result in simple language. Behind the scenes, we used tools that make the project reliable, repeatable, and easy to deploy.

## 7. If someone asks “what makes this MLOps?”

Not just training a model. We also version data and pipelines (DVC), track experiments (MLflow), serve models (API), test and automate (CI/CD), deploy (Render/Vercel), monitor metrics and drift (Prometheus/Grafana/PSI), and support retraining triggers.
