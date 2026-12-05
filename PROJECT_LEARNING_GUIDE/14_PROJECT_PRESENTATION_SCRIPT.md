# 14 - Project Presentation Script

## 2-minute introduction

"Hi, our project is MachinePulse, a predictive-maintenance MLOps system for a metro train air compressor using the MetroPT-3 sensor dataset. The goal is to detect abnormal compressor behavior early.

We built a complete pipeline: we ingest and validate the dataset, preprocess it into 5-minute readings and 1-hour windows, then train two models. A Logistic Regression model estimates failure-warning risk, and an LSTM Autoencoder detects anomalies by reconstruction error.

We didn't stop at training. We tracked experiments with MLflow on DagsHub, versioned data and pipeline with DVC, served both models through a FastAPI backend, and built a dashboard where users can input sensor windows and see predictions in plain language. We also added Docker, CI/CD, monitoring, and cloud deployment. So MachinePulse is an end-to-end ML plus MLOps project."

## 5-minute technical explanation

"MachinePulse uses the UCI MetroPT-3 dataset from a train APU compressor. The raw data contains multivariate time-series sensor readings (pressures, temperature, motor current, and digital valve/switch signals).

First, ingestion downloads the official ZIP and stores a hash manifest. Validation checks schema, row counts, timestamp ordering/duplicates, missing or invalid values, and physical ranges. Preprocessing resamples 10-second data to 5-minute intervals, derives failure and 60-minute warning labels from published failure windows, and creates chronological train/validation/test splits. The scaler is fit on normal training rows only to avoid leakage.

For modeling, we used two approaches. The baseline is a class-balanced Logistic Regression on tabular rows. The main model is a PyTorch LSTM Autoencoder trained on normal 12x15 one-hour windows; its anomaly score is mean squared reconstruction error. Thresholds are selected on validation F1.

Our reported test results show the LSTM has strong ranking performance (ROC-AUC 0.9825, AP 0.2787) but low fixed-threshold F1 due to temporal distribution shift, while the baseline performs poorly on the held-out period. We kept this as an honest limitation.

On the MLOps side, DVC versions the pipeline and artifacts, MLflow tracks experiments and registers the LSTM model. FastAPI serves `/predict` and `/predict/failure`, plus health/model/metrics endpoints. The frontend sends the same window to both endpoints and displays decisions, charts, and explanations. Prometheus and Grafana monitor service metrics and PSI drift. GitHub Actions runs CI/CD and a retraining workflow. Docker Compose runs locally; Render hosts the API and Vercel hosts the dashboard."

## 10-minute full demo/presentation flow

### Minute 0-2: Problem and idea
- Introduce predictive maintenance for train APU compressor.
- Explain why failures are costly and rare.
- State goal: detect anomalies and warning risk from sensor windows.

### Minute 2-4: Dataset and preprocessing
- Show `configs/data.yaml` and `configs/preprocess.yaml`.
- Explain 15 sensors + timestamp, 5-min resampling, 60-min warning label.
- Explain chronological split and leakage prevention.

### Minute 4-6: Models
- Explain Logistic Regression baseline (row-level warning probability).
- Explain LSTM Autoencoder (12x15 window reconstruction error).
- Mention why both are useful.

### Minute 6-7: Results
- Show reported metrics table.
- Explain ROC-AUC vs F1 and threshold transfer issue.

### Minute 7-9: Live demo
1. Open dashboard.
2. Show API health/model cards.
3. Load Neutral preset and run prediction.
4. Explain anomaly score/threshold and failure risk/threshold.
5. Load Max extreme preset and run again.
6. Show changed result and recommendation text.
7. Click a feature cell to explain sensor meaning.

### Minute 9-10: MLOps and closing
- Show DVC pipeline (`dvc.yaml`), MLflow/DagsHub, Docker, CI/CD, monitoring.
- Mention limitations (distribution shift, threshold calibration).
- Mention future improvements (adaptive thresholds, alerts, auth, better monitoring).

## Non-technical explanation (simple)

"This project watches sensor data from a train's air compressor. Think of it like a health monitor for a machine. It learns what normal behavior looks like. When the sensor readings start looking unusual, the system gives a warning.

We also made a simple website where someone can enter readings and see the result in plain language. The important part is that we didn't just build a model — we also built the full system around it so it can be tested, deployed, monitored, and improved safely."

## Demo checklist (before presenting)

- API is up (`/health` returns healthy).
- Dashboard loads and shows API online.
- Neutral and Max extreme presets work.
- You can explain one sensor (e.g., Oil_temperature or LPS).
- You can open `/docs` if asked technical API questions.
