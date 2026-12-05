# 13 - Progressive Learning Plan

Use this as a step-by-step study path. Do not jump to MLOps or deployment before understanding the data and models.

## How to use this plan
- Study one level at a time.
- Read the listed files.
- Answer the 5 questions yourself first.
- Then check the answers.
- Only move on when you can explain the level in your own words.

---

## Level 1: Understand the project idea and problem

### Goal
Know what MachinePulse is, what problem it solves, and who it is for.

### Read
- `01_PROJECT_OVERVIEW.md`
- `README.md` (top sections)
- `frontend/index.html` (hero/feature guide)

### Key concepts
- Predictive maintenance: using sensor data to detect problems early.
- APU compressor: train air-production unit (not car engine).
- Anomaly vs failure-warning: unusual pattern vs likely pre-failure pattern.

### What to remember
- Project name: MachinePulse.
- Dataset domain: MetroPT-3 train compressor sensors.
- Two outputs: LSTM anomaly result + Logistic Regression failure warning.

### Checkpoint
Can you explain the project in 30 seconds without mentioning code?

### Questions (answer first)
1. What machine does this project monitor?
2. What are the two model predictions shown in the dashboard?
3. Why is this useful in real life?
4. Is this only an ML model or a full system?
5. What dataset does it use?

### Answers
1. A metro/train Air Production Unit (APU) compressor.
2. LSTM anomaly detection and Logistic Regression failure-warning risk.
3. It can warn early about abnormal compressor behavior, reducing downtime/risk.
4. A full system (data pipeline + models + API + frontend + MLOps/deployment).
5. MetroPT-3 (UCI).

---

## Level 2: Understand the complete architecture

### Goal
See how frontend, API, models, data pipeline, and monitoring connect.

### Read
- `02_SYSTEM_ARCHITECTURE.md`
- `src/machinepulse/api/app.py`
- `frontend/app.js`
- `docker-compose.yml`

### Key concepts
- Frontend calls API with JSON.
- API loads saved artifacts and returns predictions.
- Prometheus scrapes `/metrics`; Grafana visualizes.

### What to remember
- Browser -> FastAPI -> inference classes -> JSON response -> UI.
- Main endpoints: `/health`, `/model`, `/predict`, `/predict/failure`, `/metrics`.

### Checkpoint
Draw the request flow from button click to result.

### Questions
1. Which file handles frontend button click logic?
2. Which endpoint gives LSTM anomaly result?
3. Which endpoint gives failure-warning result?
4. Where does Prometheus get metrics from?
5. Which services run in docker-compose?

### Answers
1. `frontend/app.js`.
2. `POST /predict`.
3. `POST /predict/failure`.
4. FastAPI `GET /metrics`.
5. API, frontend (nginx), Prometheus, Grafana.

---

## Level 3: Understand the dataset

### Goal
Know what data goes in, what columns mean, and how labels/splits work.

### Read
- `03_DATASET_DEEP_DIVE.md`
- `configs/data.yaml`
- `configs/preprocess.yaml`
- `src/machinepulse/data/validate.py`

### Key concepts
- Multivariate time series (analog + digital sensors).
- Warning label = 60 minutes before failure.
- Chronological split avoids time leakage.

### What to remember
- 15 sensor features + timestamp.
- 4 failure windows configured.
- Input window for LSTM is 12x15 (1 hour).

### Checkpoint
Explain one row vs one LSTM window.

### Questions
1. How many sensor features are used by models?
2. What does `target` mean?
3. Why is random split risky here?
4. What is the warning horizon?
5. What does `scaled: false` mean in API input?

### Answers
1. 15.
2. Warning or failure positive label (`max(failure_label, warning_label)`).
3. It can leak future patterns into training.
4. 60 minutes before failure start.
5. Raw values; API applies the saved training scaler to analog features.

---

## Level 4: Understand preprocessing

### Goal
Understand how raw data becomes model-ready data.

### Read
- `04_DATA_PREPROCESSING.md`
- `src/machinepulse/data/ingest.py`
- `src/machinepulse/data/preprocess.py`
- `src/machinepulse/data/sequences.py`

### Key concepts
- Ingest -> validate -> preprocess -> sequences.
- Resample 10s to 5min.
- Scaler fit on normal training rows only.
- Sequence windows must not cross time gaps.

### What to remember
- Validation is a gate before preprocessing.
- Analog mean, digital max during resampling.
- Train sequences are normal-only for autoencoder.

### Checkpoint
List preprocessing stages in order.

### Questions
1. Which script validates the raw CSV?
2. What resampling interval is used?
3. Why fit scaler on normal training rows only?
4. What is the LSTM window size?
5. Why drop windows that cross gaps?

### Answers
1. `src/machinepulse/data/validate.py`.
2. 5 minutes.
3. Prevent leakage and match normal-behavior baseline for anomaly detection.
4. 12 rows x 15 features.
5. A gap breaks true time continuity and would create invalid sequences.

---

## Level 5: Understand every ML model

### Goal
Explain both models clearly (beginner + technical).

### Read
- `05_MACHINE_LEARNING_MODELS.md`
- `src/machinepulse/models/baseline.py`
- `src/machinepulse/models/architecture.py`
- `src/machinepulse/models/lstm_autoencoder.py`
- `src/machinepulse/api/inference.py`

### Key concepts
- Logistic Regression: supervised probability for warning/failure.
- LSTM Autoencoder: reconstruct normal sequence; error = anomaly score.
- Threshold chosen on validation.

### What to remember
- Baseline input: tabular row (15 features).
- LSTM input: 12x15 sequence.
- Both served in production.

### Checkpoint
Explain both models to a non-technical person.

### Questions
1. What does Logistic Regression output?
2. What does the LSTM reconstruct?
3. How is anomaly score computed?
4. Which model is registered in MLflow registry?
5. How does API produce one-hour failure risk from row-level model?

### Answers
1. Probability/risk of warning/failure class.
2. The input 12x15 sensor window.
3. Mean squared reconstruction error.
4. `MachinePulse-LSTM-Autoencoder` (v1, Staging per project docs).
5. It computes row probabilities for 12 rows and takes the maximum.

---

## Level 6: Understand training and evaluation

### Goal
Know how models are trained, tuned/selected, and evaluated.

### Read
- `06_TRAINING_AND_EVALUATION.md`
- `src/machinepulse/models/evaluation.py`
- `README.md` (results section)

### Key concepts
- Validation-selected threshold.
- Metrics: F1, ROC-AUC, PR-AUC etc.
- Temporal shift affects threshold transfer.

### What to remember
- LSTM ROC-AUC reported 0.9825 but F1 0.0110 on test (threshold transfer issue).
- Baseline reported poor test performance.
- Do not tune on test set.

### Checkpoint
Explain why ROC-AUC can be good while F1 is bad.

### Questions
1. Which split is used to select threshold?
2. Why not pick threshold on test set?
3. What does recall measure?
4. What does precision measure?
5. What does the reported result suggest about the data over time?

### Answers
1. Validation split.
2. That would leak test information and inflate evaluation.
3. How many actual positives were caught.
4. How many predicted positives were correct.
5. Temporal distribution shift / calibration mismatch.

---

## Level 7: Understand MLOps implementation

### Goal
Explain how the project is reproducible, deployable, and monitorable.

### Read
- `07_MLOPS_IMPLEMENTATION.md`
- `dvc.yaml`, `dvc.lock`
- `src/machinepulse/tracking.py`
- `.github/workflows/ci-cd.yml`
- `.github/workflows/retrain.yml`
- `monitoring/` and `src/machinepulse/monitoring/drift.py`

### Key concepts
- DVC = data/pipeline versioning.
- MLflow = experiment tracking/registry.
- CI/CD = automated checks/build/publish.
- Drift monitoring with PSI.

### What to remember
- Git != DVC.
- Retraining endpoint is protected.
- Metrics exposed at `/metrics`.

### Checkpoint
Give 3 reasons this is MLOps.

### Questions
1. What does `dvc.lock` store?
2. What does MLflow store in this project?
3. What triggers CI/CD workflow?
4. What is PSI used for?
5. Why is `/retrain` protected?

### Answers
1. Locked hashes/versions of pipeline deps and outputs.
2. Params, metrics, artifacts, runs, and registered model metadata.
3. Push/PR to `main` (per workflow).
4. Measuring input distribution drift.
5. To prevent unauthorized retraining/dispatch actions.

---

## Level 8: Understand website functionality

### Goal
Demo the dashboard confidently.

### Read
- `08_WEBSITE_USER_MANUAL.md`
- `frontend/index.html`
- `frontend/app.js`
- `frontend/config.js`

### Key concepts
- 12x15 window input.
- Scaled vs raw mode.
- Two model outputs and plain-language summary.

### What to remember
- Demo presets are hardcoded inputs (not predictions).
- Result comes from live API calls.
- Use Neutral and Max extreme for a clear contrast.

### Checkpoint
Do a full demo without looking at notes.

### Questions
1. What does “Values already scaled” mean?
2. Which three sensors are charted?
3. Where does the API URL default come from?
4. What happens on invalid JSON?
5. What does the Max extreme preset demonstrate?

### Answers
1. Inputs are already standardized; API should not re-scale them.
2. TP2, Oil_temperature, Motor_current.
3. `frontend/config.js` (localhost or Render URL).
4. Frontend shows an error and does not load bad data silently.
5. A strong abnormal/risky case that should trigger anomaly/failure warning behavior.

---

## Level 9: Understand complete end-to-end flow

### Goal
Connect every stage into one story.

### Read
- `10_END_TO_END_WORKFLOW.md`
- `dvc.yaml`
- `scripts/container-entrypoint.sh`
- `src/machinepulse/artifacts.py`

### Key concepts
- Training path and serving path are connected by saved artifacts.
- Container startup can restore locked artifacts.

### What to remember
- Source of truth for artifacts: DVC lock + tracked outputs.
- Serving uses same feature order and scaler assumptions.

### Checkpoint
Explain “from dataset download to dashboard prediction” in 2 minutes.

### Questions
1. Which artifact ensures scaler consistency?
2. What does container entrypoint do before Uvicorn?
3. Which config defines failure windows?
4. Which file defines DVC stage order?
5. What does the frontend do after getting both predictions?

### Answers
1. `data/processed/tabular/scaler.joblib` (and preprocessing logic).
2. Restores missing locked artifacts from DVC remote.
3. `configs/preprocess.yaml`.
4. `dvc.yaml`.
5. Combines them into summary/recommendations and renders UI.

---

## Level 10: Prepare for evaluation

### Goal
Defend design choices, limitations, and tradeoffs.

### Read
- `11_EVALUATION_QUESTIONS_AND_ANSWERS.md`
- `14_PROJECT_PRESENTATION_SCRIPT.md`
- `15_LIMITATIONS_AND_FUTURE_SCOPE.md`
- `12_CODEBASE_REFERENCE.md`

### Key concepts
- Be honest about limitations.
- Use file evidence when answering.
- Distinguish “implemented” vs “recommended”.

### What to remember
- Top limitation: threshold transfer under temporal shift.
- Top strength: reproducible end-to-end MLOps pipeline.
- Always mention validation-before-test discipline.

### Checkpoint
Answer 10 random questions from doc 11 out loud.

### Questions
1. What would you improve first?
2. How do you prove no test leakage in threshold selection?
3. What if model artifacts fail to load?
4. Why not only use accuracy?
5. How would you monitor production model quality?

### Answers
1. Threshold calibration + alerting.
2. Threshold selected on validation; test only evaluated after (`baseline.py` / `lstm_autoencoder.py`).
3. API health becomes unhealthy (503) and predict returns 503; logs show load error.
4. Failure classes are imbalanced; accuracy can hide poor failure detection.
5. Track drift/latency/errors now; add labeled outcome feedback loop and periodic evaluation later.

---

## Final study checkpoint

You are ready when you can:
- explain the problem and dataset,
- explain both models and metrics,
- run/demo the dashboard,
- justify MLOps choices,
- admit limitations confidently.
