"""FastAPI application for MachinePulse production inference."""

from __future__ import annotations

import json
import logging
import os
import time
import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Any

import requests
from fastapi import FastAPI, Header, HTTPException, Request, Response, status
from fastapi.middleware.cors import CORSMiddleware
from prometheus_client import (
    CONTENT_TYPE_LATEST,
    CollectorRegistry,
    Counter,
    Gauge,
    Histogram,
    generate_latest,
)

from machinepulse.api.inference import FailureClassifier, InferenceEngine
from machinepulse.api.schemas import (
    FailurePrediction,
    FailurePredictionResponse,
    Prediction,
    PredictionRequest,
    PredictionResponse,
    RetrainRequest,
)
from machinepulse.monitoring.drift import DriftMonitor

LOGGER = logging.getLogger("machinepulse.api")


@dataclass(frozen=True)
class Settings:
    """Runtime paths and external integration settings."""

    model_path: str
    scaler_path: str
    profile_path: str
    baseline_model_path: str
    model_name: str
    model_version: str
    failure_model_name: str
    failure_model_version: str
    allowed_origins: list[str]
    retrain_webhook_url: str | None
    retrain_webhook_token: str | None
    retrain_api_key: str | None

    @classmethod
    def from_environment(cls) -> Settings:
        """Read deployment settings without placing credentials in source control."""
        origins = os.getenv("ALLOWED_ORIGINS", "*")
        return cls(
            model_path=os.getenv("MODEL_PATH", "models/lstm_autoencoder/lstm_autoencoder.pt"),
            scaler_path=os.getenv("SCALER_PATH", "data/processed/tabular/scaler.joblib"),
            profile_path=os.getenv("REFERENCE_PROFILE_PATH", "configs/reference_profile.json"),
            baseline_model_path=os.getenv(
                "BASELINE_MODEL_PATH",
                "models/baseline/logistic_regression.joblib",
            ),
            model_name=os.getenv("MODEL_NAME", "MachinePulse-LSTM-Autoencoder"),
            model_version=os.getenv("MODEL_VERSION", "1"),
            failure_model_name=os.getenv(
                "FAILURE_MODEL_NAME",
                "MachinePulse-Logistic-Regression",
            ),
            failure_model_version=os.getenv("FAILURE_MODEL_VERSION", "1"),
            allowed_origins=[item.strip() for item in origins.split(",") if item.strip()],
            retrain_webhook_url=os.getenv("RETRAIN_WEBHOOK_URL"),
            retrain_webhook_token=os.getenv("RETRAIN_WEBHOOK_TOKEN"),
            retrain_api_key=os.getenv("RETRAIN_API_KEY"),
        )


class ServiceMetrics:
    """Isolated Prometheus registry for API, model, and drift health."""

    def __init__(self) -> None:
        self.registry = CollectorRegistry()
        self.requests = Counter(
            "machinepulse_http_requests_total",
            "HTTP requests handled by the inference service",
            ("method", "endpoint", "status"),
            registry=self.registry,
        )
        self.latency = Histogram(
            "machinepulse_request_latency_seconds",
            "Inference endpoint latency",
            ("endpoint",),
            registry=self.registry,
        )
        self.predictions = Counter(
            "machinepulse_predictions_total",
            "Model decisions returned",
            ("label",),
            registry=self.registry,
        )
        self.anomaly_scores = Histogram(
            "machinepulse_anomaly_score",
            "LSTM reconstruction-error distribution",
            buckets=(0.001, 0.005, 0.01, 0.02, 0.05, 0.1, 0.2, 0.5, 1, 2, 5, 10),
            registry=self.registry,
        )
        self.failure_predictions = Counter(
            "machinepulse_failure_predictions_total",
            "Logistic Regression failure-warning decisions",
            ("label",),
            registry=self.registry,
        )
        self.failure_probabilities = Histogram(
            "machinepulse_failure_probability",
            "Window-level failure-risk probability distribution",
            buckets=(0.01, 0.05, 0.1, 0.2, 0.4, 0.6, 0.8, 0.9, 0.95, 0.99),
            registry=self.registry,
        )
        self.model_ready = Gauge(
            "machinepulse_model_ready",
            "Whether all model artifacts loaded successfully",
            registry=self.registry,
        )
        self.failure_model_ready = Gauge(
            "machinepulse_failure_model_ready",
            "Whether the failure-classification model loaded successfully",
            registry=self.registry,
        )
        self.drift_maximum_psi = Gauge(
            "machinepulse_drift_maximum_psi",
            "Maximum rolling feature PSI",
            registry=self.registry,
        )
        self.drifted_features = Gauge(
            "machinepulse_drifted_features",
            "Number of features above the PSI threshold",
            registry=self.registry,
        )


def _structured_log(event: str, **fields: object) -> None:
    LOGGER.info(json.dumps({"event": event, **fields}, sort_keys=True))


def create_app(
    *,
    engine: InferenceEngine | None = None,
    failure_classifier: FailureClassifier | None = None,
    settings: Settings | None = None,
    drift_monitor: DriftMonitor | None = None,
) -> FastAPI:
    """Build the application, with dependency injection for deterministic tests."""
    runtime_settings = settings or Settings.from_environment()
    service_metrics = ServiceMetrics()
    started_at = time.monotonic()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        app.state.engine = engine
        app.state.failure_classifier = failure_classifier
        app.state.load_error = None
        app.state.failure_load_error = None
        if app.state.engine is None:
            try:
                app.state.engine = InferenceEngine.from_artifacts(
                    runtime_settings.model_path,
                    runtime_settings.scaler_path,
                    runtime_settings.profile_path,
                    model_name=runtime_settings.model_name,
                    model_version=runtime_settings.model_version,
                )
            except Exception as error:  # service stays alive so /health explains failure
                app.state.load_error = f"{type(error).__name__}: {error}"
                LOGGER.exception("Model artifacts could not be loaded")
        if app.state.failure_classifier is None:
            try:
                app.state.failure_classifier = FailureClassifier.from_artifact(
                    runtime_settings.baseline_model_path,
                    model_name=runtime_settings.failure_model_name,
                    model_version=runtime_settings.failure_model_version,
                )
                if (
                    app.state.engine is not None
                    and app.state.failure_classifier.feature_names
                    != app.state.engine.feature_names
                ):
                    raise ValueError(
                        "Failure-classifier features do not match the inference contract"
                    )
            except Exception as error:
                app.state.failure_classifier = None
                app.state.failure_load_error = f"{type(error).__name__}: {error}"
                LOGGER.exception("Failure-classification artifact could not be loaded")
        app.state.drift_monitor = drift_monitor or DriftMonitor.from_path(
            runtime_settings.profile_path
        )
        service_metrics.model_ready.set(1 if app.state.engine is not None else 0)
        service_metrics.failure_model_ready.set(
            1 if app.state.failure_classifier is not None else 0
        )
        _structured_log(
            "service_started",
            model_ready=app.state.engine is not None,
            failure_model_ready=app.state.failure_classifier is not None,
            model_version=runtime_settings.model_version,
        )
        yield

    app = FastAPI(
        title="MachinePulse Predictive Maintenance API",
        version="2.1.0",
        description=(
            "LSTM anomaly detection, Logistic Regression failure classification, service "
            "metrics, drift monitoring, and retraining."
        ),
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=runtime_settings.allowed_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type", "X-Retrain-Key"],
    )

    @app.middleware("http")
    async def record_http_metrics(request: Request, call_next: Any) -> Response:
        before = time.perf_counter()
        response_status = 500
        try:
            response = await call_next(request)
            response_status = response.status_code
            return response
        finally:
            route = request.scope.get("route")
            endpoint = getattr(route, "path", request.url.path)
            service_metrics.requests.labels(
                method=request.method,
                endpoint=endpoint,
                status=str(response_status),
            ).inc()
            service_metrics.latency.labels(endpoint=endpoint).observe(time.perf_counter() - before)

    @app.get("/", tags=["service"])
    def service_index() -> dict[str, str]:
        return {
            "service": "MachinePulse Predictive Maintenance API",
            "documentation": "/docs",
            "health": "/health",
            "metrics": "/metrics",
            "failure_prediction": "/predict/failure",
        }

    @app.get("/health", tags=["service"])
    def health(response: Response) -> dict[str, object]:
        ready = app.state.engine is not None
        if not ready:
            response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        drift = app.state.drift_monitor.summary()
        return {
            "status": "healthy" if ready else "unhealthy",
            "model_ready": ready,
            "model_name": runtime_settings.model_name,
            "model_version": runtime_settings.model_version,
            "failure_model_ready": app.state.failure_classifier is not None,
            "failure_model_name": runtime_settings.failure_model_name,
            "failure_model_version": runtime_settings.failure_model_version,
            "uptime_seconds": round(time.monotonic() - started_at, 3),
            "drift": drift,
            "error": app.state.load_error,
            "failure_error": app.state.failure_load_error,
        }

    @app.get("/model", tags=["model"])
    def model_contract() -> dict[str, object]:
        if app.state.engine is None:
            raise HTTPException(status_code=503, detail="Model artifacts are not ready")
        active_engine: InferenceEngine = app.state.engine
        return {
            "model_name": active_engine.model_name,
            "model_version": active_engine.model_version,
            "sequence_length": active_engine.sequence_length,
            "feature_names": active_engine.feature_names,
            "input_shape": [active_engine.sequence_length, len(active_engine.feature_names)],
            "threshold": active_engine.threshold,
            "failure_classifier": (
                {
                    "model_name": app.state.failure_classifier.model_name,
                    "model_version": app.state.failure_classifier.model_version,
                    "threshold": app.state.failure_classifier.threshold,
                    "aggregation": "maximum five-minute row probability in the one-hour window",
                }
                if app.state.failure_classifier is not None
                else None
            ),
        }

    @app.post("/predict", response_model=PredictionResponse, tags=["model"])
    def predict(payload: PredictionRequest) -> PredictionResponse:
        if app.state.engine is None:
            raise HTTPException(status_code=503, detail="Model artifacts are not ready")
        active_engine: InferenceEngine = app.state.engine
        request_id = str(uuid.uuid4())
        started = time.perf_counter()
        try:
            batch = active_engine.predict(payload.instances, already_scaled=payload.scaled)
        except ValueError as error:
            raise HTTPException(status_code=422, detail=str(error)) from error

        drift = app.state.drift_monitor.update(batch.scaled_values)
        maximum_psi = drift.get("maximum_psi")
        if isinstance(maximum_psi, int | float):
            service_metrics.drift_maximum_psi.set(float(maximum_psi))
        drifted = drift.get("drifted_features", [])
        service_metrics.drifted_features.set(len(drifted) if isinstance(drifted, list) else 0)

        predictions: list[Prediction] = []
        for score, anomaly in zip(batch.scores, batch.anomalies, strict=True):
            label = "anomaly" if bool(anomaly) else "normal"
            service_metrics.predictions.labels(label=label).inc()
            service_metrics.anomaly_scores.observe(float(score))
            predictions.append(
                Prediction(
                    anomaly=bool(anomaly),
                    label=label,
                    score=float(score),
                    threshold=active_engine.threshold,
                )
            )
        _structured_log(
            "prediction_completed",
            request_id=request_id,
            batch_size=len(predictions),
            anomalies=sum(item.anomaly for item in predictions),
            latency_ms=round((time.perf_counter() - started) * 1000, 3),
            drift_status=drift["status"],
        )
        return PredictionResponse(
            request_id=request_id,
            model_name=active_engine.model_name,
            model_version=active_engine.model_version,
            predictions=predictions,
            drift=drift,
        )

    @app.post(
        "/predict/failure",
        response_model=FailurePredictionResponse,
        tags=["model"],
    )
    def predict_failure(payload: PredictionRequest) -> FailurePredictionResponse:
        if app.state.engine is None:
            raise HTTPException(status_code=503, detail="Preprocessing artifacts are not ready")
        if app.state.failure_classifier is None:
            raise HTTPException(
                status_code=503,
                detail="Failure-classification artifact is not ready",
            )
        request_id = str(uuid.uuid4())
        started = time.perf_counter()
        active_engine: InferenceEngine = app.state.engine
        classifier: FailureClassifier = app.state.failure_classifier
        try:
            scaled = active_engine.scale(payload.instances, already_scaled=payload.scaled)
            batch = classifier.predict(scaled)
        except ValueError as error:
            raise HTTPException(status_code=422, detail=str(error)) from error

        predictions: list[FailurePrediction] = []
        for probability, warning in zip(
            batch.probabilities,
            batch.warnings,
            strict=True,
        ):
            label = "failure_warning" if bool(warning) else "normal"
            service_metrics.failure_predictions.labels(label=label).inc()
            service_metrics.failure_probabilities.observe(float(probability))
            predictions.append(
                FailurePrediction(
                    failure_warning=bool(warning),
                    label=label,
                    probability=float(probability),
                    threshold=classifier.threshold,
                )
            )
        _structured_log(
            "failure_prediction_completed",
            request_id=request_id,
            batch_size=len(predictions),
            warnings=sum(item.failure_warning for item in predictions),
            latency_ms=round((time.perf_counter() - started) * 1000, 3),
        )
        return FailurePredictionResponse(
            request_id=request_id,
            model_name=classifier.model_name,
            model_version=classifier.model_version,
            aggregation="maximum five-minute row probability in the one-hour window",
            predictions=predictions,
        )

    @app.get("/metrics", include_in_schema=False)
    def metrics() -> Response:
        return Response(
            content=generate_latest(service_metrics.registry),
            media_type=CONTENT_TYPE_LATEST,
        )

    @app.post("/retrain", tags=["operations"])
    def retrain(
        payload: RetrainRequest,
        x_retrain_key: str | None = Header(default=None),
    ) -> dict[str, object]:
        if (
            not runtime_settings.retrain_api_key
            or x_retrain_key != runtime_settings.retrain_api_key
        ):
            raise HTTPException(status_code=403, detail="Invalid or missing retraining key")
        if not runtime_settings.retrain_webhook_url:
            raise HTTPException(status_code=503, detail="Retraining webhook is not configured")
        current_drift = app.state.drift_monitor.summary()
        if not payload.force and not current_drift["drift_detected"]:
            raise HTTPException(
                status_code=409,
                detail="No drift detected; set force=true for a manual retraining run",
            )
        headers = {"Accept": "application/vnd.github+json"}
        if runtime_settings.retrain_webhook_token:
            headers["Authorization"] = f"Bearer {runtime_settings.retrain_webhook_token}"
        webhook_response = requests.post(
            runtime_settings.retrain_webhook_url,
            headers=headers,
            json={
                "event_type": "machinepulse-retrain",
                "client_payload": {"reason": payload.reason},
            },
            timeout=15,
        )
        if webhook_response.status_code not in {200, 201, 202, 204}:
            raise HTTPException(
                status_code=502,
                detail=f"Retraining webhook returned {webhook_response.status_code}",
            )
        _structured_log("retraining_requested", reason=payload.reason)
        return {"status": "accepted", "reason": payload.reason, "drift": current_drift}

    return app


app = create_app()
