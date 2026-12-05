# 15 - Limitations and Future Scope

## A. Current limitations (honest)

### 1. Data and evaluation limitations
- **Local artifacts missing in checkout:** raw/processed data, models, and metrics reports are DVC-managed and not present in this workspace; exact local recomputation of dataset stats was not possible here.
- **Temporal distribution shift:** reported results show LSTM ranking is strong but fixed threshold transfer is poor on later period (ROC-AUC high, F1 low).
- **Small number of labeled failure events:** only 4 published failure windows in config; limits robustness of supervised evaluation.
- **Threshold calibration:** static validation-selected threshold may not generalize across periods.

### 2. Modeling limitations
- **No root-cause diagnosis:** models flag anomaly/risk but do not identify exact faulty component.
- **Baseline is simple linear model:** useful baseline but may underfit complex temporal patterns.
- **LSTM autoencoder explanation is limited:** reconstruction error is not fully interpretable per sensor by default.

### 3. Serving/product limitations
- **No user auth/rate limiting on predict endpoints** (retrain endpoint is protected by key, but prediction endpoints are open).
- **Single-window UI input:** frontend sends one window at a time (API supports batch).
- **Demo presets are hardcoded** in frontend (good for demo, not real sensor ingestion).
- **No persistent prediction database** for historical user inputs/results.

### 4. MLOps/operations limitations
- **Drift detection is basic PSI only:** no automated alerts or advanced drift diagnosis.
- **No automated model promotion/approval gate** beyond staging registration.
- **No production SLO/alerting integration** (PagerDuty/Slack/email).
- **Retraining trigger exists but operational governance is basic** (manual/scheduled/dispatch; needs careful secret management).

## B. Future improvements (practical next steps)

### Near-term (high value)
1. **Threshold calibration / adaptive thresholding**
   - use rolling calibration or percentile-based thresholds by operating mode.
2. **Add alerting rules**
   - Prometheus alert rules for high 5xx rate, latency, drift PSI, anomaly spikes.
3. **Add auth + rate limiting**
   - protect public endpoints and prevent abuse.
4. **Persist inference logs/results**
   - store request metadata and predictions for audit/analysis (without sensitive data).

### Medium-term
5. **Model explainability for anomalies**
   - per-feature reconstruction error contribution to show which sensors drove anomaly.
6. **Better evaluation under drift**
   - rolling backtests, time-series cross-validation, periodic recalibration.
7. **Data/feature pipeline for live streams**
   - ingest real sensor stream, windowing service, online inference.
8. **Model comparison and promotion policy**
   - champion/challenger evaluation before staging/production promotion.

### Long-term
9. **Root-cause / fault-type classification**
   - multi-class fault diagnosis if labeled fault types expand.
10. **Full production observability**
    - centralized logs/metrics/traces, SLO dashboards, incident runbooks.
11. **Human-in-the-loop feedback**
    - maintenance feedback to confirm true/false alarms and improve retraining data.

## C. What to say confidently in evaluation

- "The project is complete as an end-to-end MLOps demo, but we intentionally documented limitations."
- "The main technical limitation is threshold transfer under temporal distribution shift."
- "The next improvement would be adaptive thresholding plus monitoring alerts."
