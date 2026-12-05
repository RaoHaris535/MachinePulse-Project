# 04 - Data Preprocessing

This document explains the actual preprocessing implemented in code.

## Pipeline order (actual)

From `dvc.yaml`:
1. `ingest` -> `src/machinepulse/data/ingest.py`
2. `validate` -> `src/machinepulse/data/validate.py`
3. `preprocess` -> `src/machinepulse/data/preprocess.py`
4. `sequences` -> `src/machinepulse/data/sequences.py` (for LSTM)

`validate` is a hard dependency before `preprocess` (DVC deps include `reports/metrics/data_validation.json`).

## 1) Ingestion (`src/machinepulse/data/ingest.py`)

**What happens**
- Reads config (`configs/data.yaml`).
- Downloads ZIP from official UCI URL (streamed in chunks).
- Extracts only configured archive member (`MetroPT3(AirCompressor).csv`).
- Computes SHA-256 hash and writes `data/raw/manifest.json`.
- Skips re-download if a verified local copy exists (unless `--force`).

**Why**
- Reproducible, traceable data source.
- Avoids manual download mistakes.
- Verifies integrity with hashes.

**Command**
```bash
python -m machinepulse.data.ingest --config configs/data.yaml
```

**Outputs**
- `data/raw/MetroPT3(AirCompressor).csv` (DVC-managed, not in git)
- `data/raw/manifest.json`

## 2) Validation (`src/machinepulse/data/validate.py`)

**What happens (actual checks)**
- Loads CSV in chunks (`chunk_rows: 100000`).
- Checks required columns exist (`timestamp` + 15 sensors).
- Allows optional index columns (`index`, `Unnamed: 0`).
- Validates timestamp parse/format (`%Y-%m-%d %H:%M:%S`), ordering, duplicates.
- Checks missing values, non-numeric values, infinite values.
- Checks physical ranges for analog sensors and binary domains for digital sensors.
- Checks expected row count min/max (1,500,000 to 1,520,000).
- Writes report to `reports/metrics/data_validation.json`.
- Exits non-zero if checks fail.

**Why**
- Prevents bad data from silently entering training.
- Acts as a data-quality gate (MLOps practice).

**Command**
```bash
python -m machinepulse.data.validate --config configs/data.yaml
```

**Output**
- `reports/metrics/data_validation.json`

## 3) Tabular preprocessing (`src/machinepulse/data/preprocess.py`)

**Input**
- Raw CSV (`configs/preprocess.yaml` -> `data/raw/MetroPT3(AirCompressor).csv`)
- Failure events and split config.

**What happens**
1. Reads selected columns (timestamp + 7 analog + 8 digital).
2. Sorts by timestamp and sets timestamp as index.
3. Resamples to 5-minute intervals (`resample_rule: 5min`):
   - analog features: mean
   - digital features: max
4. Drops intervals with missing feature values after resample.
5. Creates labels from failure windows:
   - `failure_label` = inside failure interval
   - `warning_label` = within 60 minutes before failure start
   - `target` = failure OR warning
   - `event_id` = event name / none
6. Assigns chronological split (`train`/`validation`/`test`) using configured boundaries.
7. Fits `StandardScaler` on **normal training rows only** (`target == 0` and split == train).
8. Transforms analog features for all splits with that scaler.
9. Saves per-split parquet files, scaler, metadata.

**Why these choices**
- 10s -> 5min resampling reduces noise and data size while keeping trends.
- Chronological split avoids time leakage.
- Scaler fit on normal training rows avoids leakage and matches anomaly-detection goal.
- Warning horizon (60 min) creates a practical “early warning” label for baseline.

**Command**
```bash
python -m machinepulse.data.preprocess --config configs/preprocess.yaml
```

**Outputs** (DVC-managed)
- `data/processed/tabular/train.parquet`
- `data/processed/tabular/validation.parquet`
- `data/processed/tabular/test.parquet`
- `data/processed/tabular/scaler.joblib`
- `data/processed/tabular/metadata.json`
- `reports/metrics/preprocessing.json`

## 4) Sequence generation (`src/machinepulse/data/sequences.py`)

**Input**
- Processed tabular parquet splits.

**What happens**
- Uses `window_rows: 12`, `stride_rows: 1`, `expected_interval_minutes: 5`.
- Finds valid window starts only where consecutive timestamps have expected 5-minute interval (no gaps).
- Builds arrays:
  - `X`: shape `(n_windows, 12, 15)`
  - `y`: window target = 1 if any row in window has target 1
  - `failure_any`: any failure row in window
  - `warning_any`: any warning row in window
  - `end_timestamp`: timestamp of last row in window
- For training split, keeps normal windows only when `train_normal_only: true`.

**Why**
- LSTM needs fixed-length sequences.
- 12 x 5 minutes = 1 hour context window.
- Gap handling prevents windows that jump over missing time.
- Normal-only training fits the autoencoder anomaly-detection approach.

**Command**
```bash
python -m machinepulse.data.sequences --config configs/preprocess.yaml
```

**Outputs** (DVC-managed)
- `data/processed/sequences/train.npz`
- `data/processed/sequences/validation.npz`
- `data/processed/sequences/test.npz`
- `reports/metrics/sequences.json`

## 5) What the model receives after preprocessing

### Logistic Regression baseline
- Tabular rows from parquet (`train/validation/test`)
- Feature columns in configured order (15 sensors)
- Scaled analog values + digital values
- Target column `target`

### LSTM Autoencoder
- `X` numpy arrays from `.npz` sequence files
- Shape: `(batch, 12, 15)`
- Trained to reconstruct normal sequences; anomaly score = mean squared reconstruction error.

## 6) How to verify this stage

```bash
# after dvc pull/repro
python -c "import pandas as pd; print(pd.read_parquet('data/processed/tabular/train.parquet').shape)"
python -c "import numpy as np; d=np.load('data/processed/sequences/train.npz'); print(d['X'].shape)"
```

(These commands work only when DVC artifacts are present locally.)
