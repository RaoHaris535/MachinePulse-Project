"""Request and response schemas for the inference service."""

from __future__ import annotations

from typing import Annotated

from pydantic import BaseModel, Field


class PredictionRequest(BaseModel):
    """One or more one-hour sensor windows in feature order."""

    instances: Annotated[list[list[list[float]]], Field(min_length=1, max_length=128)]
    scaled: bool = Field(
        default=False,
        description="Set true only when values are already scaled by the Phase 1 scaler.",
    )


class Prediction(BaseModel):
    """Anomaly decision for one sequence."""

    anomaly: bool
    label: str
    score: float
    threshold: float


class PredictionResponse(BaseModel):
    """Batch prediction result with model and drift metadata."""

    request_id: str
    model_name: str
    model_version: str
    predictions: list[Prediction]
    drift: dict[str, object]


class FailurePrediction(BaseModel):
    """Failure-warning decision from the Logistic Regression baseline."""

    failure_warning: bool
    label: str
    probability: float
    threshold: float


class FailurePredictionResponse(BaseModel):
    """Batch failure-classification result for one-hour windows."""

    request_id: str
    model_name: str
    model_version: str
    aggregation: str
    predictions: list[FailurePrediction]


class RetrainRequest(BaseModel):
    """Request a remote retraining workflow run."""

    reason: str = Field(default="manual", min_length=1, max_length=200)
    force: bool = False
