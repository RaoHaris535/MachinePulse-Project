# 05 - Machine Learning Models

This project uses **two ML models**. Both are real, trained/evaluated in code, and both are served by the API.

## Quick comparison

| Aspect | Logistic Regression (Baseline) | LSTM Autoencoder (Main) |
|---|---|---|
| File | `src/machinepulse/models/baseline.py` | `src/machinepulse/models/lstm_autoencoder.py` |
| Library | scikit-learn | PyTorch |
| Input | one 5-minute tabular row (15 features) | one 1-hour sequence (12 rows x 15 features) |
| Main task | predict failure-warning probability | detect anomaly via reconstruction error |
| Training label usage | supervised (`target`) | trained on normal sequences only |
| Output in training | class probability/metrics | reconstruction error / anomaly metrics |
| API endpoint | `/predict/failure` | `/predict` |
| Artifact | `models/baseline/logistic_regression.joblib` | `models/lstm_autoencoder/lstm_autoencoder.pt` |
| Registry | not registered in MLflow registry (logged as run model/artifacts) | registered as `MachinePulse-LSTM-Autoencoder` (Staging, v1) |

## Are they independent or together?

- **Training:** independent stages in DVC (`baseline` depends on tabular data; `lstm_autoencoder` depends on sequences).
- **Serving:** both loaded by same FastAPI app. Frontend calls both endpoints in parallel and shows both results.
- **Role:** LSTM is the main anomaly detector; Logistic Regression is a baseline/failure-warning risk classifier.

---

## Model A: Logistic Regression Baseline

### 1. Beginner explanation
Imagine a simple decision formula that looks at sensor values and gives a probability: “How likely is this reading close to a failure/warning period?” It is fast, simple, and easy to inspect.

### 2. Technical explanation
- Algorithm: `sklearn.linear_model.LogisticRegression`
- Config (`configs/models.yaml`):
  - `solver: liblinear`
  - `class_weight: balanced`
  - `max_iter: 1000`
  - `regularization_c: 1.0` (C)
  - `random_seed: 42`
- Features: 15 sensor columns.
- Training data: `data/processed/tabular/train.parquet` (`X` features, `y=target`).
- Threshold selection: `select_f1_threshold(y_validation, validation_scores)` in `models/evaluation.py` (max F1 on precision-recall curve).
- Evaluation: accuracy, balanced accuracy, precision, recall, specificity, F1, ROC-AUC, average precision, confusion matrix (validation + test).

### 3. Project-level implementation
- Loads split parquets (`_load_split`).
- Fits model on train.
- Gets probabilities via `predict_proba(... )[:,1]` for validation/test.
- Picks threshold on validation only.
- Saves bundle with `model`, `features`, `threshold` (`joblib.dump`).
- Saves metrics JSON and figures (coefficients, confusion matrices, ROC/PR curves).
- Logs to MLflow when tracking config provided.

### 4. Input/output
- **Training input:** rows x 15 features.
- **Training output:** probability of positive class (warning/failure).
- **Serving input:** one-hour window (12x15) after scaling; classifier runs per 5-min row.
- **Serving output:** max row probability in the 1-hour window + threshold + warning/normal label (`api/inference.py`, `FailureClassifier.predict`).

### 5. Strengths / weaknesses
**Strengths**
- Simple, fast, interpretable coefficients.
- Good baseline for comparison.
- Handles class imbalance with `class_weight=balanced`.

**Weaknesses**
- Linear decision boundary; may miss complex temporal patterns.
- Uses row-level tabular view (not sequence modeling like LSTM).
- Performance can degrade under time distribution shift (observed in reported results).

---

## Model B: LSTM Autoencoder (Main model)

### 1. Beginner explanation
This model learns what “normal” compressor behavior looks like over one hour. You give it a 1-hour sequence of sensor readings. It tries to reconstruct (rebuild) the same sequence. If it rebuilds poorly, the pattern is unusual -> anomaly.

### 2. Technical explanation
- Architecture (`src/machinepulse/models/architecture.py`): `LSTMAutoencoder(nn.Module)`
  - LSTM encoder -> linear to latent vector -> linear expansion -> LSTM decoder -> linear output layer.
  - Forward reconstructs batch shaped `(batch, time, features)`.
- Config (`configs/models.yaml`):
  - hidden_size 32, latent_size 16, num_layers 1, dropout 0.0
  - batch_size 256, epochs 12, learning_rate 0.001, weight_decay 0.00001
  - early_stopping_patience 3, min_delta 0.00001
  - device cpu, num_threads 4, random_seed 42
- Training data: normal-only training sequences (`train.npz` X). Validation normal sequences used for early stopping loss.
- Loss: MSE reconstruction loss (`nn.MSELoss`).
- Anomaly score: mean squared reconstruction error per sequence (`reconstruction_scores`).
- Threshold: selected on validation scores using max-F1 (`select_f1_threshold`).
- Final evaluation: validation + test binary metrics.

### 3. Project-level implementation
- Loads sequence splits (`.npz`).
- Sets deterministic seeds/threads.
- Trains with early stopping on validation normal loss.
- Computes validation/test reconstruction scores.
- Selects threshold on validation.
- Saves checkpoint (`.pt`) containing `state_dict`, model dims, threshold.
- Saves training history, metrics JSON, plots.
- Logs params/metrics/artifacts to MLflow.
- Registers model in MLflow Model Registry as `MachinePulse-LSTM-Autoencoder` and transitions to `Staging`.

### 4. Input/output
- **Input:** `(batch, 12, 15)` float tensor/array.
- **Output (model):** reconstructed sequence of same shape.
- **Output (serving decision):** reconstruction error score; anomaly if score >= threshold.

### 5. Strengths / weaknesses
**Strengths**
- Learns temporal patterns across 1-hour windows.
- Does not require failure labels for training the autoencoder itself (uses normal windows).
- Strong ranking performance reported (ROC-AUC/PR-AUC much better than baseline).

**Weaknesses**
- Fixed threshold may not transfer across distribution shifts.
- More complex than baseline; harder to explain than linear coefficients.
- Reconstruction error says “anomalous” but not exact root cause.

---

## Why these models were chosen

- **Logistic Regression:** simple supervised baseline for warning/failure prediction; interpretable and fast.
- **LSTM Autoencoder:** suited to multivariate time-series anomaly detection where failures are rare and temporal context matters.

## Which model does what in the website

- **Run live prediction** button sends the same window to both endpoints.
- “Model decision / Anomaly model (LSTM)” card = LSTM `/predict` result.
- “Failure-warning model (Logistic Regression)” card = `/predict/failure` result.
- The UI combines them into a plain-language summary.

## Code path (user input -> model -> UI)

1. User edits table/JSON in `frontend/index.html`.
2. `frontend/app.js` builds payload and POSTs to `/predict` and `/predict/failure`.
3. `src/machinepulse/api/app.py` validates request and calls inference classes.
4. `src/machinepulse/api/inference.py` scales inputs and runs models.
5. API returns JSON decisions.
6. `app.js` renders labels, scores, bars, explanation, recommendations.
