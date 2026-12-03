"""Contract tests for the FastAPI inference service."""

from pathlib import Path

import numpy as np
from fastapi.testclient import TestClient

from machinepulse.api.app import Settings, create_app
from machinepulse.api.inference import PredictionBatch
from machinepulse.monitoring.drift import DriftMonitor


class StubEngine:
    model_name = "test-model"
    model_version = "test-version"
    sequence_length = 2
    feature_names = ["a", "b"]
    threshold = 0.5

    def predict(self, values: object, *, already_scaled: bool) -> PredictionBatch:
        array = np.asarray(values, dtype=np.float32)
        if array.shape[1:] != (2, 2):
            raise ValueError("instances must have shape (batch, 2, 2)")
        scores = np.asarray([0.25 if already_scaled else 0.75] * len(array))
        return PredictionBatch(scores, scores >= self.threshold, array)


def _settings() -> Settings:
    return Settings(
        model_path="unused",
        scaler_path="unused",
        profile_path="unused",
        model_name="test-model",
        model_version="test-version",
        allowed_origins=["*"],
        retrain_webhook_url=None,
        retrain_webhook_token=None,
        retrain_api_key=None,
    )


def _client() -> TestClient:
    profile = {
        "features": [
            {"name": "a", "bin_edges": [-1e30, 0, 1e30], "probabilities": [0.5, 0.5]},
            {"name": "b", "bin_edges": [-1e30, 0, 1e30], "probabilities": [0.5, 0.5]},
        ]
    }
    app = create_app(
        engine=StubEngine(),  # type: ignore[arg-type]
        settings=_settings(),
        drift_monitor=DriftMonitor(profile, minimum_rows=100),
    )
    return TestClient(app)


def test_health_and_model_contract() -> None:
    with _client() as client:
        health = client.get("/health")
        model = client.get("/model")
    assert health.status_code == 200
    assert health.json()["model_ready"] is True
    assert model.json()["input_shape"] == [2, 2]


def test_predict_and_prometheus_metrics() -> None:
    with _client() as client:
        response = client.post(
            "/predict",
            json={"instances": [[[0, 0], [0, 0]]], "scaled": True},
        )
        metrics = client.get("/metrics")
    assert response.status_code == 200
    assert response.json()["predictions"][0]["label"] == "normal"
    assert response.json()["request_id"]
    assert "machinepulse_predictions_total" in metrics.text


def test_predict_rejects_wrong_shape() -> None:
    with _client() as client:
        response = client.post("/predict", json={"instances": [[[0, 0]]], "scaled": True})
    assert response.status_code == 422
    assert "shape" in response.json()["detail"]


def test_production_profile_exists() -> None:
    assert Path("configs/reference_profile.json").is_file()
