#!/bin/sh
set -eu

model_path="${MODEL_PATH:-models/lstm_autoencoder/lstm_autoencoder.pt}"
scaler_path="${SCALER_PATH:-data/processed/tabular/scaler.joblib}"
baseline_model_path="${BASELINE_MODEL_PATH:-models/baseline/logistic_regression.joblib}"

if [ ! -f "$model_path" ] || [ ! -f "$scaler_path" ] || [ ! -f "$baseline_model_path" ]; then
    echo "Model artifacts are missing; restoring the versioned outputs from DVC."
    python -m machinepulse.artifacts \
        --target models/lstm_autoencoder \
        --target models/baseline \
        --target data/processed/tabular
fi

exec uvicorn machinepulse.api.app:app \
    --host 0.0.0.0 \
    --port "${PORT:-8000}" \
    --workers "${WEB_CONCURRENCY:-1}" \
    --proxy-headers \
    --forwarded-allow-ips="*"
