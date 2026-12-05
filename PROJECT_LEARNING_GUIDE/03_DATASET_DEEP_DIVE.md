# 03 - Dataset Deep Dive

## 1. Dataset identity (confirmed)

- **Dataset:** MetroPT-3 (MetroPT-3 Dataset / Air Compressor)
- **Configured source URL:** `https://archive.ics.uci.edu/static/public/791/metropt+3+dataset.zip` (`configs/data.yaml`)
- **Archive member used:** `MetroPT3(AirCompressor).csv` (`configs/data.yaml`)
- **Raw local path (when ingested):** `data/raw/MetroPT3(AirCompressor).csv`
- **Manifest path:** `data/raw/manifest.json`

## 2. What the dataset represents (simple real-world explanation)

This dataset comes from sensors on a **metro/train Air Production Unit (APU) compressor**. The compressor produces compressed air used by pneumatic systems. Sensors measure pressures, temperature, motor current, and digital valve/switch signals over time.

In simple terms: every row is like a “health check reading” of the compressor taken every few seconds. MachinePulse learns what normal behavior looks like and flags unusual/failure-like behavior.

## 3. Dataset shape and size (evidence-based)

### Confirmed from code/config/lock
- **DVC locked raw output (`dvc.lock`, ingest stage):** `data/raw` size = `218,300,918` bytes, `nfiles = 2` (CSV + manifest).
- **Validation expected rows (`configs/data.yaml`):** min `1,500,000`, max `1,520,000`.
- **README/CONTRIBUTOR_CONTEXT (project docs):** about 1.5 million ten-second observations; raw CSV ~218 MB.

### Not computed locally in this workspace
The actual raw CSV is **not present** in this checkout (`data/raw` has only `.gitkeep`), so exact row/column count was not recalculated by reading the CSV here.

## 4. Columns / features

From `configs/data.yaml` (`required_columns` / `numeric_columns`) there are **16 columns total**:

1. `timestamp` (time column)
2. `TP2` (analog)
3. `TP3` (analog)
4. `H1` (analog)
5. `DV_pressure` (analog)
6. `Reservoirs` (analog)
7. `Oil_temperature` (analog)
8. `Motor_current` (analog)
9. `COMP` (digital)
10. `DV_eletric` (digital)
11. `Towers` (digital)
12. `MPG` (digital)
13. `LPS` (digital)
14. `Pressure_switch` (digital)
15. `Oil_level` (digital)
16. `Caudal_impulses` (digital)

**Model feature count:** 15 sensor features (all except timestamp). LSTM/API input shape is `[12, 15]`.

## 5. Data types and validation rules

### Timestamp
- column: `timestamp`
- format: `%Y-%m-%d %H:%M:%S`
- checks: parseable, ordered, no duplicate timestamps (`src/machinepulse/data/validate.py`)

### Numeric/range checks (`configs/data.yaml`)
| Feature | Type | Rule |
|---|---|---|
| TP2 | analog | min -1.0, max 20.0 |
| TP3 | analog | min -1.0, max 20.0 |
| H1 | analog | min -1.0, max 20.0 |
| DV_pressure | analog | min -1.0, max 20.0 |
| Reservoirs | analog | min -1.0, max 20.0 |
| Oil_temperature | analog | min 0.0, max 150.0 |
| Motor_current | analog | min -1.0, max 50.0 |
| COMP,DV_eletric,Towers,MPG,LPS,Pressure_switch,Oil_level,Caudal_impulses | digital | allowed values {0,1} (also accepts 0.0/1.0) |

Validation also checks missing values, non-numeric values, and infinite values.

## 6. Feature meanings (plain language)

Based on `configs/data.yaml` names and frontend feature guide (`frontend/app.js` FEATURE_META):

| Feature | Unit/type | Meaning (simple) |
|---|---|---|
| TP2 | bar, analog | Compressor pressure. |
| TP3 | bar, analog | Pneumatic panel pressure after compressor. |
| H1 | bar, analog | Pressure drop related to cyclonic separator discharge. |
| DV_pressure | bar, analog | Air-dryer discharge pressure drop (can be near 0 under load). |
| Reservoirs | bar, analog | Downstream reservoir pressure (air storage). |
| Oil_temperature | °C, analog | Compressor oil temperature. |
| Motor_current | A, analog | Motor current (roughly off/offloaded/load/start pattern). |
| COMP | 0/1 digital | Air intake valve state. |
| DV_eletric | 0/1 digital | Outlet valve under-load signal. |
| Towers | 0/1 digital | Drying tower selector (tower 1/2). |
| MPG | 0/1 digital | Load/start signal related to low APU pressure. |
| LPS | 0/1 digital | Low-pressure signal. |
| Pressure_switch | 0/1 digital | Discharge/pilot control signal. |
| Oil_level | 0/1 digital | Oil level warning indicator. |
| Caudal_impulses | 0/1 digital | Airflow pulse signal. |

## 7. Labels / target (important)

The raw dataset is described as a sensor time series; MachinePulse derives labels from published failure intervals (`configs/preprocess.yaml`):

### Failure events (exact config)
| ID | Start | End | Type |
|---|---|---|---|
| failure_01 | 2020-04-18 00:00:00 | 2020-04-18 23:59:59 | air_leak |
| failure_02 | 2020-05-29 23:30:00 | 2020-05-30 06:00:00 | air_leak |
| failure_03 | 2020-06-05 10:00:00 | 2020-06-07 14:30:00 | air_leak |
| failure_04 | 2020-07-15 14:30:00 | 2020-07-15 19:00:00 | air_leak |

### Derived columns (`preprocess.py`)
- `failure_label`: 1 during failure interval.
- `warning_label`: 1 in the 60 minutes before failure start (`warning_horizon_minutes: 60`).
- `target`: `max(failure_label, warning_label)` (positive if warning or failure).
- `event_id`: failure event id or `none`.

## 8. Split strategy (chronological, leakage-aware)

Configured in `configs/preprocess.yaml`:
- `train_end: 2020-05-31 23:59:59`
- `validation_end: 2020-06-30 23:59:59`
- test = remaining data after validation_end

This means:
- **Train** contains earlier period (includes failure_01 and failure_02 by dates).
- **Validation** contains next period (includes failure_03).
- **Test** contains later period (includes failure_04).

This is a **time-based split** (not random, not stratified random). It is appropriate for time series and reduces leakage.

## 9. Missing values / duplicates / imbalance

### What validation checks
- missing values per required column
- duplicate timestamps
- non-numeric and infinite values
- range/domain violations
(see `src/machinepulse/data/validate.py`)

### What we cannot claim locally
Exact missing-value counts and class distribution are not available in this checkout because raw/processed artifacts and metrics JSONs are not present locally. The validation report (`reports/metrics/data_validation.json`) is DVC-managed and absent.

### Class imbalance (conceptual + project evidence)
Failures/warnings are rare compared with normal operation (only 4 failure windows over months of data). This is why:
- baseline uses `class_weight: balanced`
- metrics include precision/recall/F1/ROC-AUC/average precision, not accuracy alone

## 10. Preprocessing and input to model

Raw 10-second observations are resampled to 5-minute intervals (`preprocess.py`):
- analog features: mean
- digital features: max
- empty intervals dropped
- analog scaler (`StandardScaler`) fit on **normal training rows only**

LSTM sequences (`sequences.py`):
- window = 12 rows (12 x 5 min = 60 min)
- stride = 1
- must not cross timestamp gaps
- training sequences use normal-only windows (`train_normal_only: true`)

So final LSTM input is a tensor/array of shape **(batch, 12, 15)**.

## 11. Potential leakage risks (and how project handles them)

Handled:
- Chronological split (no future data in train).
- Scaler fit on normal training rows only.
- Validation threshold selected on validation set; test used for final evaluation.
- LSTM trains on normal training sequences only.

Still possible / to watch:
- distribution shift between periods (project reports this).
- tuning choices can still be influenced by validation repeatedly (common in small projects).

## 12. Why this dataset was selected

- Real industrial predictive-maintenance problem.
- Multivariate time series with analog + digital sensors.
- Public UCI source with published failure windows (allows supervised warning labels for baseline evaluation).
- Large enough to demonstrate real data engineering/MLOps concerns.
