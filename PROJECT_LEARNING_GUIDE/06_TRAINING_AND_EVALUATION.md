# 06 - Training and Evaluation

## 1. What “training” means in this project

- **Logistic Regression:** learns coefficients/weights from labeled tabular rows (`target` = warning/failure or not).
- **LSTM Autoencoder:** learns to reconstruct normal 1-hour sequences. It is not trained with failure labels as class targets; labels are used for evaluation/threshold selection.

## 2. Training commands (actual)

### Baseline
```bash
python -m machinepulse.models.baseline \
  --config configs/models.yaml \
  --tracking-config configs/tracking.yaml
```
Optional local-only (no MLflow): add `--skip-mlflow`.

### LSTM Autoencoder
```bash
python -m machinepulse.models.lstm_autoencoder \
  --config configs/models.yaml \
  --tracking-config configs/tracking.yaml
```

### Full pipeline (includes both, in order)
```bash
dvc repro
```

## 3. How training is implemented

### Baseline (`src/machinepulse/models/baseline.py`)
- Loads `train/validation/test.parquet` from `configs/models.yaml -> baseline.input_dir`.
- Builds `X` from 15 features, `y` from `target`.
- Creates `LogisticRegression(C=1.0, class_weight='balanced', max_iter=1000, random_state=42, solver='liblinear')`.
- `fit()` on train.
- `predict_proba()` on validation/test.
- Selects threshold on validation using F1 (`select_f1_threshold`).
- Computes `binary_metrics()` on validation and test.
- Saves model bundle (`joblib`), metrics JSON, coefficient CSV, confusion matrices, ROC/PR curves.
- Logs params/metrics/artifacts/model to MLflow if tracking enabled.

### LSTM (`src/machinepulse/models/lstm_autoencoder.py`)
- Loads `train/validation/test.npz` sequence arrays.
- Uses normal validation sequences for early stopping (`validation["X"][validation["y"] == 0]`).
- Sets seeds (`np`, `torch`) and CPU thread count.
- Trains with Adam + MSE loss.
- Early stopping on validation normal reconstruction loss (`patience=3`, `min_delta=0.00001`).
- Computes reconstruction-error scores for validation/test.
- Selects threshold on validation F1.
- Saves `.pt` checkpoint (state_dict + architecture params + threshold), history JSON, metrics JSON, plots.
- Logs to MLflow and registers model as `MachinePulse-LSTM-Autoencoder` in Staging.

## 4. Metrics used (what they mean)

| Metric | Meaning | Good/bad interpretation |
|---|---|---|
| Accuracy | overall fraction correct | misleading on imbalanced data |
| Balanced accuracy | average of recall for each class | better when classes imbalanced |
| Precision | of predicted positives, how many were truly positive | high = few false alarms |
| Recall | of actual positives, how many were caught | high = few missed failures/warnings |
| Specificity | true negative rate | high = normal cases correctly ignored |
| F1 | harmonic mean of precision and recall | balances false alarms/misses |
| ROC-AUC | ranking quality across thresholds | 0.5 random, 1.0 perfect |
| Average precision (PR-AUC) | precision-recall area/summary | useful for rare positive class |
| Confusion matrix | TP/FP/TN/FN counts | shows error type |

Code: `src/machinepulse/models/evaluation.py`.

## 5. Actual reported results (from repository evidence)

Source: `README.md` (Phase 1 results table), consistent with `CONTRIBUTOR_CONTEXT.md`. Local `reports/metrics/*.json` files are DVC-managed and not present in this checkout.

| Model | Test F1 | Test ROC-AUC | Test average precision |
|---|---:|---:|---:|
| Logistic Regression baseline | 0.0000 | 0.0249 | 0.0023 |
| LSTM Autoencoder | 0.0110 | 0.9825 | 0.2787 |

### How to interpret this honestly

- **LSTM** ranks anomalies very well on the test period (ROC-AUC 0.9825 is strong ranking).
- But fixed-threshold classification is poor on that later period (F1 0.0110), meaning the validation-selected threshold did not transfer cleanly.
- **Logistic Regression** performed poorly on the held-out test period under this split/shift.
- This indicates **temporal distribution shift** / threshold calibration issue across failure periods.

## 6. Thresholds (actual/configured serving)

From `CONTRIBUTOR_CONTEXT.md` and live artifact behavior:
- LSTM anomaly threshold: ~`0.0344577581`
- Logistic Regression failure threshold: ~`0.9772018023`

Thresholds are selected on validation (not test), which is good practice.

## 7. Overfitting / underfitting / shift

- No local training curves JSON/PNG are present in workspace (DVC-managed), so we cannot numerically inspect epoch-by-epoch loss here.
- But code logs training and validation normal loss every epoch and uses early stopping.
- Reported result pattern (good ranking, poor transferred threshold) points more to **distribution shift / calibration drift** than classic train-set memorization alone.
- The project explicitly documents this limitation (good scientific honesty).

## 8. Where evaluation artifacts go (when generated)

- `reports/metrics/baseline.json`
- `reports/metrics/lstm_autoencoder.json`
- `reports/figures/baseline/*` (coefficients, confusion matrices, curves)
- `reports/figures/lstm_autoencoder/*` (training curve, score distributions, confusion matrices, curves)

## 9. How to verify/evaluate

```bash
# run tests (fast)
uv run pytest -q

# run baseline only (requires processed tabular data)
python -m machinepulse.models.baseline --config configs/models.yaml --tracking-config configs/tracking.yaml --skip-mlflow

# run LSTM only (requires sequence data)
python -m machinepulse.models.lstm_autoencoder --config configs/models.yaml --tracking-config configs/tracking.yaml --skip-mlflow

# show DVC tracked metrics (if artifacts present)
dvc metrics show
```
