"""Contract tests for the FastAPI inference service."""

from pathlib import Path

import numpy as np
from fastapi.testclient import TestClient

from machinepulse.api.app import Settings, create_app
from machinepulse.api.inference import FailurePredictionBatch, PredictionBatch
from machinepulse.monitoring.drift import DriftMonitor


class StubEngine:
    model_name = "test-model"
    model_version = "test-version"
    sequence_length = 2
    feature_names = ["a", "b"]
    threshold = 0.5

    def scale(self, values: object, *, already_scaled: bool) -> np.ndarray:
        array = np.asarray(values, dtype=np.float32)
        if array.shape[1:] != (2, 2):
            raise ValueError("instances must have shape (batch, 2, 2)")
        return array

    def predict(self, values: object, *, already_scaled: bool) -> PredictionBatch:
        array = np.asarray(values, dtype=np.float32)
        if array.shape[1:] != (2, 2):
            raise ValueError("instances must have shape (batch, 2, 2)")
        scores = np.asarray([0.25 if already_scaled else 0.75] * len(array))
        return PredictionBatch(scores, scores >= self.threshold, array)


class StubFailureClassifier:
    model_name = "test-failure-model"
    model_version = "test-version"
    feature_names = ["a", "b"]
    threshold = 0.6

    def predict(self, scaled_values: object) -> FailurePredictionBatch:
        array = np.asarray(scaled_values, dtype=np.float32)
        probabilities = np.asarray([0.7] * len(array))
        return FailurePredictionBatch(probabilities, probabilities >= self.threshold)


def _settings() -> Settings:
    return Settings(
        model_path="unused",
        scaler_path="unused",
        profile_path="unused",
        baseline_model_path="unused",
        model_name="test-model",
        model_version="test-version",
        failure_model_name="test-failure-model",
        failure_model_version="test-version",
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
        failure_classifier=StubFailureClassifier(),  # type: ignore[arg-type]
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
    assert health.json()["failure_model_ready"] is True
    assert model.json()["input_shape"] == [2, 2]
    assert model.json()["failure_classifier"]["threshold"] == 0.6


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
    assert "machinepulse_anomaly_score_bucket" in metrics.text


def test_failure_prediction_and_prometheus_metrics() -> None:
    with _client() as client:
        response = client.post(
            "/predict/failure",
            json={"instances": [[[0, 0], [0, 0]]], "scaled": True},
        )
        metrics = client.get("/metrics")
    assert response.status_code == 200
    prediction = response.json()["predictions"][0]
    assert prediction["label"] == "failure_warning"
    assert prediction["probability"] == 0.7
    assert response.json()["aggregation"].startswith("maximum")
    assert "machinepulse_failure_predictions_total" in metrics.text
    assert "machinepulse_failure_probability_bucket" in metrics.text


def test_predict_rejects_wrong_shape() -> None:
    with _client() as client:
        response = client.post("/predict", json={"instances": [[[0, 0]]], "scaled": True})
    assert response.status_code == 422
    assert "shape" in response.json()["detail"]


def test_production_profile_exists() -> None:
    assert Path("configs/reference_profile.json").is_file()
