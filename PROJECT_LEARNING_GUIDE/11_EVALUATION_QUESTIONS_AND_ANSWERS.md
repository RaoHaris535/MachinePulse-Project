# 11 - Evaluation Questions and Answers

These questions are designed for a university/MLOps project evaluation. Each answer includes a simple explanation, a technical explanation, evidence (file/path), and a follow-up.

## A. Project idea and objectives

### Q1. What is MachinePulse?
- **Simple:** A system that checks train air-compressor sensor data and warns when something looks abnormal or risky.
- **Technical:** An end-to-end predictive-maintenance MLOps project using MetroPT-3 time-series data, a Logistic Regression baseline, an LSTM Autoencoder, FastAPI serving, DVC/MLflow reproducibility, and monitoring/deployment.
- **Evidence:** `README.md`, `pyproject.toml`, `src/machinepulse/api/app.py`.
- **Follow-up:** Which part is ML and which part is MLOps?

### Q2. What problem does it solve?
- **Simple:** It helps detect compressor problems early.
- **Technical:** It performs anomaly detection and failure-warning risk estimation on multivariate compressor telemetry windows.
- **Evidence:** `configs/preprocess.yaml`, `src/machinepulse/models/*`, `frontend/app.js`.
- **Follow-up:** Is it predicting exact failure time?

### Q3. Who are the target users?
- **Simple:** Maintenance staff, engineers, and evaluators/demo users.
- **Technical:** Operators/maintenance engineers for decision support; developers/MLOps engineers for pipeline/deployment; instructors evaluating reproducibility.
- **Evidence:** `README.md`, `frontend/index.html`.
- **Follow-up:** What would a real operator need beyond this dashboard?

### Q4. Why is this an MLOps project, not just ML?
- **Simple:** It doesn’t stop at training; it also deploys, tracks, and monitors models.
- **Technical:** Includes DVC pipelines, MLflow tracking/registry, FastAPI serving, Docker, CI/CD, Prometheus/Grafana monitoring, drift detection, and retraining trigger.
- **Evidence:** `dvc.yaml`, `tracking.py`, `.github/workflows/`, `Dockerfile`, `monitoring/`.
- **Follow-up:** Which MLOps practices are missing?

### Q5. What is the real-world machine in the dataset?
- **Simple:** A train/metro air compressor (APU), not a car engine.
- **Technical:** MetroPT-3 air production unit compressor sensor telemetry with analog pressures/temperature/current and digital control signals.
- **Evidence:** `configs/data.yaml`, `frontend/app.js` feature metadata, `README.md`.
- **Follow-up:** Why does domain matter when explaining features?

## B. Dataset and data understanding

### Q6. Which dataset is used?
- **Simple:** MetroPT-3.
- **Technical:** UCI MetroPT-3 dataset, ZIP downloaded from configured UCI URL, CSV member `MetroPT3(AirCompressor).csv`.
- **Evidence:** `configs/data.yaml`, `src/machinepulse/data/ingest.py`.
- **Follow-up:** How do you verify the downloaded file is correct?

### Q7. What are the model features?
- **Simple:** 15 sensor readings like pressure, temperature, motor current, and switch signals.
- **Technical:** 7 analog + 8 digital features: TP2, TP3, H1, DV_pressure, Reservoirs, Oil_temperature, Motor_current, COMP, DV_eletric, Towers, MPG, LPS, Pressure_switch, Oil_level, Caudal_impulses.
- **Evidence:** `configs/data.yaml`, `configs/preprocess.yaml`, `api/schemas`/`inference`.
- **Follow-up:** Why must feature order stay fixed?

### Q8. What is the dataset shape?
- **Simple:** About 1.5 million rows of sensor readings over time, with 15 sensor columns plus timestamp.
- **Technical:** Raw CSV is DVC-managed locally absent; config validates expected rows 1,500,000–1,520,000 and 16 required columns including timestamp. Processed LSTM input becomes windows of shape 12x15.
- **Evidence:** `configs/data.yaml`, `dvc.lock` (raw size 218,300,918 bytes), `sequences.py`.
- **Follow-up:** What is the difference between raw rows and model windows?

### Q9. What is the target/label?
- **Simple:** Whether a reading is in a failure or near-failure warning period.
- **Technical:** `failure_label` from published failure intervals, `warning_label` for 60 minutes before failure start, `target = max(failure_label, warning_label)`.
- **Evidence:** `configs/preprocess.yaml`, `src/machinepulse/data/preprocess.py`.
- **Follow-up:** Why include a warning horizon?

### Q10. Why is chronological splitting used?
- **Simple:** Because this is time-series data; future should not train the past.
- **Technical:** Time-based split avoids leakage and better simulates deployment; train/validation/test boundaries are fixed in config.
- **Evidence:** `configs/preprocess.yaml`, `preprocess.assign_split()`.
- **Follow-up:** What can go wrong with random split here?

### Q11. Is there class imbalance?
- **Simple:** Yes, failures are rare.
- **Technical:** Only 4 failure windows across the dataset period; positives are sparse. Baseline uses `class_weight='balanced'` and evaluation uses PR-AUC/F1/ROC-AUC.
- **Evidence:** `configs/preprocess.yaml`, `configs/models.yaml`, `evaluation.py`.
- **Follow-up:** Why is accuracy not enough?

## C. Data preprocessing and feature engineering

### Q12. How is raw data ingested?
- **Simple:** The code downloads the official ZIP and extracts the needed CSV.
- **Technical:** `ingest.py` streams the UCI ZIP, extracts configured member, computes SHA-256, writes manifest, and skips verified existing copy unless forced.
- **Evidence:** `src/machinepulse/data/ingest.py`, `configs/data.yaml`.
- **Follow-up:** Why store a manifest?

### Q13. What validation checks are performed?
- **Simple:** It checks the file has correct columns, valid timestamps, and sensible values.
- **Technical:** Schema, row-count range, timestamp parse/order/duplicates, missing/non-numeric/infinite values, analog ranges, binary domains.
- **Evidence:** `src/machinepulse/data/validate.py`.
- **Follow-up:** What happens if validation fails?

### Q14. How is preprocessing done?
- **Simple:** Raw 10-second data is averaged into 5-minute rows and labeled.
- **Technical:** Resample to 5min (`analog mean`, `digital max`), derive labels, chronological split, fit StandardScaler on normal training rows only, save parquet/scaler/metadata.
- **Evidence:** `src/machinepulse/data/preprocess.py`.
- **Follow-up:** Why fit scaler only on normal training rows?

### Q15. How are LSTM sequences created?
- **Simple:** We cut data into 1-hour chunks.
- **Technical:** Sliding windows of 12 rows with stride 1, expected 5-minute interval; windows cannot cross gaps; train uses normal-only windows.
- **Evidence:** `src/machinepulse/data/sequences.py`, `configs/preprocess.yaml`.
- **Follow-up:** Why reject windows with missing time gaps?

### Q16. What does the model receive after preprocessing?
- **Simple:** Clean numeric sensor inputs.
- **Technical:** Baseline gets 15-feature tabular rows; LSTM gets `(batch, 12, 15)` scaled windows.
- **Evidence:** `baseline.py`, `lstm_autoencoder.py`, `api/inference.py`.
- **Follow-up:** Are digital features scaled?

### Q17. How is data leakage prevented?
- **Simple:** We don’t let future or test information affect training.
- **Technical:** Chronological split, scaler fit on normal training rows only, threshold selected on validation not test, train sequences normal-only.
- **Evidence:** `preprocess.py`, `baseline.py`, `lstm_autoencoder.py`.
- **Follow-up:** Is leakage still possible?

## D. Machine learning algorithms

### Q18. Which models are used?
- **Simple:** Logistic Regression and an LSTM Autoencoder.
- **Technical:** Scikit-learn LogisticRegression baseline for warning classification; PyTorch LSTM Autoencoder for sequence reconstruction anomaly detection.
- **Evidence:** `configs/models.yaml`, `models/baseline.py`, `models/lstm_autoencoder.py`.
- **Follow-up:** Which one is primary?

### Q19. Why Logistic Regression?
- **Simple:** It’s a simple baseline to compare against.
- **Technical:** Fast, interpretable linear classifier with probabilistic outputs and class-weight handling for imbalance.
- **Evidence:** `baseline.py`, config params.
- **Follow-up:** What are its limits on this problem?

### Q20. Why LSTM Autoencoder?
- **Simple:** It understands patterns over time and can detect unusual sequences.
- **Technical:** LSTM captures temporal dependencies in multivariate windows; autoencoder trained on normal behavior uses reconstruction error as anomaly score.
- **Evidence:** `architecture.py`, `lstm_autoencoder.py`.
- **Follow-up:** Why not a plain classifier only?

### Q21. How does the LSTM Autoencoder work?
- **Simple:** It compresses a sequence then tries to rebuild it.
- **Technical:** Encoder LSTM -> latent linear layer -> decoder seed/decoder LSTM -> output linear reconstruction; MSE over reconstructed sequence gives anomaly score.
- **Evidence:** `src/machinepulse/models/architecture.py`, `lstm_autoencoder.py`.
- **Follow-up:** What does high reconstruction error mean?

### Q22. What is the LSTM input shape?
- **Simple:** 12 time steps and 15 sensors.
- **Technical:** `(batch, 12, 15)` representing one hour of 5-minute sensor readings.
- **Evidence:** `sequences.py`, `inference.py`, `README.md`.
- **Follow-up:** Why 12 rows?

### Q23. Are the two models used together?
- **Simple:** Yes, the dashboard shows both.
- **Technical:** Independent artifacts/endpoints; frontend calls `/predict` and `/predict/failure` in parallel and renders both decisions.
- **Evidence:** `frontend/app.js`, `api/app.py`.
- **Follow-up:** Can one be warning while the other is normal?

## E. Model training and evaluation

### Q24. How is the baseline trained?
- **Simple:** Train on labeled rows and pick a threshold.
- **Technical:** Fit LogisticRegression on train split, score validation/test with predict_proba, choose threshold by validation max-F1, save bundle and metrics.
- **Evidence:** `models/baseline.py`.
- **Follow-up:** Why choose threshold on validation?

### Q25. How is the LSTM trained?
- **Simple:** Train it to rebuild normal windows.
- **Technical:** Adam + MSE on normal train sequences, early stopping on normal validation reconstruction loss, score by reconstruction MSE, threshold from validation F1.
- **Evidence:** `models/lstm_autoencoder.py`.
- **Follow-up:** Why use normal-only training?

### Q26. Which metrics are used?
- **Simple:** Accuracy, precision, recall, F1, ROC-AUC, PR-AUC, confusion matrix.
- **Technical:** `binary_metrics()` computes accuracy, balanced accuracy, precision, recall, specificity, F1, ROC-AUC, average precision, TP/FP/TN/FN.
- **Evidence:** `models/evaluation.py`.
- **Follow-up:** Which metric matters most for rare failures?

### Q27. What were the actual results?
- **Simple:** LSTM ranked anomalies much better; baseline was poor on test period.
- **Technical:** Reported test: LogReg F1 0.0000, ROC-AUC 0.0249, AP 0.0023; LSTM F1 0.0110, ROC-AUC 0.9825, AP 0.2787.
- **Evidence:** `README.md`, `CONTRIBUTOR_CONTEXT.md`.
- **Follow-up:** Why can ROC-AUC be good but F1 low?

### Q28. Is there overfitting or drift?
- **Simple:** The main issue reported is distribution shift over time.
- **Technical:** Strong LSTM ranking but poor fixed-threshold transfer suggests temporal shift/calibration issue; early stopping reduces overfitting risk.
- **Evidence:** README limitation text, LSTM early stopping code.
- **Follow-up:** How would you detect this in production?

## F. MLOps practices

### Q29. What does DVC do here?
- **Simple:** It tracks data/model files and the pipeline.
- **Technical:** `dvc.yaml` defines stages; `dvc.lock` pins hashes/outputs; DagsHub S3 remote stores artifacts.
- **Evidence:** `dvc.yaml`, `dvc.lock`, `.dvc/config`.
- **Follow-up:** Difference between `dvc repro` and `python ...` commands?

### Q30. What does MLflow do here?
- **Simple:** It saves experiment runs and model info.
- **Technical:** Tracks params/metrics/artifacts remotely on DagsHub; registers LSTM model version in Staging.
- **Evidence:** `tracking.py`, `configs/tracking.yaml`, model scripts.
- **Follow-up:** What is model registry?

### Q31. What is the difference between Git and DVC?
- **Simple:** Git is for code/text; DVC is for big data/model files and data pipelines.
- **Technical:** Git versions source/configs; DVC versions large artifacts via metadata and remote storage while keeping Git lightweight.
- **Evidence:** `.gitignore`, `data/.gitignore` patterns in DVC use, `dvc.yaml`.
- **Follow-up:** Why not commit model.pt to Git?

### Q32. How are experiments reproducible?
- **Simple:** Same configs, code, data versions, and commands can reproduce runs.
- **Technical:** Fixed seeds/configs, DVC-locked pipeline, pinned deps (`uv.lock`), versioned artifacts/metrics.
- **Evidence:** `configs/*.yaml`, `dvc.lock`, `pyproject.toml`, `uv.lock`.
- **Follow-up:** What breaks reproducibility?

### Q33. What does Docker do in this project?
- **Simple:** Packages the app so it runs consistently.
- **Technical:** Dockerfile builds Python 3.11 runtime with uv-installed deps, non-root user, healthcheck; compose runs API/frontend/Prometheus/Grafana.
- **Evidence:** `Dockerfile`, `docker-compose.yml`.
- **Follow-up:** Why is the model not baked into the image?

## G. Website/frontend/backend integration

### Q34. How does frontend communicate with backend?
- **Simple:** The browser sends requests to the API.
- **Technical:** `fetch()` POSTs JSON to `/predict` and `/predict/failure`; GETs `/health` and `/model`.
- **Evidence:** `frontend/app.js`.
- **Follow-up:** What happens if CORS is wrong?

### Q35. What happens when user clicks Run live prediction?
- **Simple:** The page sends sensor values and shows results.
- **Technical:** JS validates/builds payload, calls both endpoints in parallel, handles errors, renders scores/labels/bars/recommendations and updates charts/health.
- **Evidence:** `frontend/app.js` click handler.
- **Follow-up:** Why call both endpoints in parallel?

### Q36. How are invalid inputs handled?
- **Simple:** The app shows an error.
- **Technical:** Frontend checks missing/non-numeric/digital 0-1 and JSON shape; API returns 422 for shape/value errors and 503 when artifacts unavailable.
- **Evidence:** `frontend/app.js`, `api/inference.py`, `api/app.py`.
- **Follow-up:** Give an example of a 422.

### Q37. What does the dashboard show besides prediction?
- **Simple:** Health, model versions, drift status, charts, and sensor explanations.
- **Technical:** Displays service readiness, uptime, model/failure model version, drift rows/status, sensor traces, selected-feature metadata, request IDs.
- **Evidence:** `frontend/index.html`, `frontend/app.js`.
- **Follow-up:** Which values come from `/health` vs `/predict`?

## H. Deployment and inference

### Q38. Is this real deployment or only local inference?
- **Simple:** Both.
- **Technical:** Local FastAPI/Compose supported; cloud deployment configured for Render (API) and Vercel (frontend) with live URLs in README.
- **Evidence:** `render.yaml`, `vercel.json`, `README.md`.
- **Follow-up:** What is the difference between local Docker and Render?

### Q39. How does Render get model artifacts?
- **Simple:** It downloads the needed model files at startup.
- **Technical:** Container entrypoint checks artifacts and runs `python -m machinepulse.artifacts` to restore locked DVC outputs from DagsHub S3 using env creds.
- **Evidence:** `scripts/container-entrypoint.sh`, `src/machinepulse/artifacts.py`, `Dockerfile`.
- **Follow-up:** Why not store weights in image?

### Q40. What does `/health` return?
- **Simple:** Whether the service and models are ready.
- **Technical:** status, model readiness, model names/versions, uptime, drift summary, load errors.
- **Evidence:** `api/app.py` `/health`.
- **Follow-up:** Why return 503 when not ready?

## I. Monitoring, drift, and retraining

### Q41. What metrics are monitored?
- **Simple:** Requests, speed, prediction results, and drift.
- **Technical:** Prometheus counters/histograms/gauges for HTTP requests/latency, anomaly/failure decisions, score/probability distributions, readiness, PSI/drifted feature count.
- **Evidence:** `api/app.py` ServiceMetrics.
- **Follow-up:** How would you add alerting?

### Q42. How is drift detected?
- **Simple:** Compare recent inputs to training data patterns.
- **Technical:** PSI per feature against training histogram bins from `configs/reference_profile.json`, rolling sample window, threshold 0.2.
- **Evidence:** `src/machinepulse/monitoring/drift.py`, `configs/reference_profile.json`.
- **Follow-up:** What does `insufficient_data` mean?

### Q43. How does retraining work?
- **Simple:** A protected API can trigger a retraining workflow.
- **Technical:** `POST /retrain` checks API key, optionally requires drift or force, then posts GitHub `repository_dispatch`; workflow runs DVC/MLflow retraining steps.
- **Evidence:** `api/app.py`, `.github/workflows/retrain.yml`.
- **Follow-up:** Why protect this endpoint?

## J. Results, limitations, and improvements

### Q44. Why is LSTM F1 low if ROC-AUC is high?
- **Simple:** It ranks well, but the chosen cutoff didn’t transfer well.
- **Technical:** ROC-AUC measures ranking across thresholds; F1 depends on one fixed threshold selected on validation that may drift on later test period.
- **Evidence:** evaluation logic + README limitation.
- **Follow-up:** How could threshold be adapted?

### Q45. What are main limitations?
- **Simple:** Data shift, limited demo inputs, and some production hardening missing.
- **Technical:** Temporal shift affects fixed-threshold performance; no auth/rate limiting on predict; drift monitor basic; no automated quality gating/alerts; demo windows hardcoded in frontend.
- **Evidence:** README limitations, app/frontend code.
- **Follow-up:** Which limitation would you fix first?

### Q46. What would you improve next?
- **Simple:** Better calibration, alerts, and real sensor integration.
- **Technical:** threshold calibration/adaptive thresholding, alerting, auth/rate limits, batch ingestion endpoint/streaming, model monitoring on labeled outcomes, canary deploy/rollback.
- **Evidence:** inferred from gaps; see limitations doc.
- **Follow-up:** How would you monitor real production accuracy?

### Q47. What happens if dataset changes?
- **Simple:** You should rerun validation and pipeline and version new data.
- **Technical:** New data hash/manifest changes; DVC detects changed deps/outs; rerun `dvc repro`, revalidate, retrain, compare metrics, update lock/artifacts.
- **Evidence:** `dvc.lock`, `ingest.py`, `validate.py`.
- **Follow-up:** Which stages would rerun first?

### Q48. How do you know which dataset version trained a model?
- **Simple:** DVC lock and manifests/MLflow records give the trace.
- **Technical:** `dvc.lock` records data/output hashes; manifest stores source hash; MLflow logs run params/artifacts; configs are versioned.
- **Evidence:** `dvc.lock`, `data/raw/manifest.json` (when generated), `tracking.py`.
- **Follow-up:** Can Git alone tell you this?

### Q49. What if backend cannot load model?
- **Simple:** API reports unhealthy/not ready.
- **Technical:** lifespan catches load errors, sets `model_ready` false, `/health` returns 503 with error; predict endpoints return 503.
- **Evidence:** `api/app.py`.
- **Follow-up:** How does container startup reduce this risk?

### Q50. What is the difference between training and inference?
- **Simple:** Training learns from data; inference uses the learned model to make predictions.
- **Technical:** Training runs scripts to fit parameters and save artifacts/metrics; inference loads saved artifacts and computes predictions for new windows via API.
- **Evidence:** `models/*` vs `api/inference.py`.
- **Follow-up:** Why should inference not change model weights?

### Q51. How would you scale this system?
- **Simple:** Run more API instances and use a real data pipeline.
- **Technical:** Horizontal API replicas behind load balancer, external metrics/log aggregation, batch/stream ingestion, auth, model registry promotion policy, scheduled evaluation.
- **Evidence:** containerized stateless API design.
- **Follow-up:** What state makes scaling harder now?

### Q52. Why are there two /predict endpoints?
- **Simple:** One gives anomaly score, other gives failure-warning risk.
- **Technical:** `/predict` serves LSTM reconstruction anomaly detection; `/predict/failure` serves Logistic Regression probability with max-row aggregation over the window.
- **Evidence:** `api/app.py`, `inference.py`.
- **Follow-up:** Why aggregate failure risk by maximum row probability?
