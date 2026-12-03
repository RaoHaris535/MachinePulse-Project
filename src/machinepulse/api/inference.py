"""Load the Phase 1 LSTM artifacts and run production inference."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import torch
from torch.utils.data import DataLoader, TensorDataset

from machinepulse.models.architecture import LSTMAutoencoder


@dataclass(frozen=True)
class PredictionBatch:
    """Scores, decisions, and scaled values produced by one inference call."""

    scores: np.ndarray
    anomalies: np.ndarray
    scaled_values: np.ndarray


@dataclass(frozen=True)
class FailurePredictionBatch:
    """Window-level failure risks aggregated from five-minute row predictions."""

    probabilities: np.ndarray
    warnings: np.ndarray


class FailureClassifier:
    """Phase 1 Logistic Regression baseline exposed for window-level inference."""

    def __init__(
        self,
        *,
        model: Any,
        threshold: float,
        feature_names: list[str],
        model_name: str = "MachinePulse-Logistic-Regression",
        model_version: str = "1",
    ) -> None:
        self.model = model
        self.threshold = float(threshold)
        self.feature_names = feature_names
        self.model_name = model_name
        self.model_version = model_version

    @classmethod
    def from_artifact(
        cls,
        model_path: str | Path,
        *,
        model_name: str = "MachinePulse-Logistic-Regression",
        model_version: str = "1",
    ) -> FailureClassifier:
        """Restore the joblib bundle produced by the Phase 1 baseline stage."""
        bundle = joblib.load(model_path)
        required = {"model", "features", "threshold"}
        missing = required - set(bundle)
        if missing:
            raise ValueError(f"Baseline artifact is missing fields: {sorted(missing)}")
        return cls(
            model=bundle["model"],
            threshold=float(bundle["threshold"]),
            feature_names=list(bundle["features"]),
            model_name=model_name,
            model_version=model_version,
        )

    def predict(self, scaled_values: np.ndarray) -> FailurePredictionBatch:
        """Return the maximum row-level failure probability in each one-hour window."""
        values = np.asarray(scaled_values, dtype=np.float32)
        if values.ndim != 3 or values.shape[2] != len(self.feature_names):
            raise ValueError(
                "scaled instances must have shape "
                f"(batch, sequence, {len(self.feature_names)}); received {tuple(values.shape)}"
            )
        if not np.isfinite(values).all():
            raise ValueError("instances must contain only finite numeric values")
        row_probabilities = self.model.predict_proba(
            values.reshape(-1, len(self.feature_names))
        )[:, 1].reshape(values.shape[0], values.shape[1])
        window_probabilities = row_probabilities.max(axis=1).astype(np.float64)
        return FailurePredictionBatch(
            probabilities=window_probabilities,
            warnings=window_probabilities >= self.threshold,
        )


class InferenceEngine:
    """In-memory LSTM Autoencoder and its fitted preprocessing artifacts."""

    def __init__(
        self,
        *,
        model: LSTMAutoencoder,
        scaler: Any,
        threshold: float,
        feature_names: list[str],
        analog_features: list[str],
        sequence_length: int,
        model_name: str,
        model_version: str,
        batch_size: int = 256,
    ) -> None:
        self.model = model.eval()
        self.scaler = scaler
        self.threshold = float(threshold)
        self.feature_names = feature_names
        self.analog_features = analog_features
        self.sequence_length = sequence_length
        self.model_name = model_name
        self.model_version = model_version
        self.batch_size = batch_size
        self._analog_indices = [feature_names.index(name) for name in analog_features]

    @classmethod
    def from_artifacts(
        cls,
        model_path: str | Path,
        scaler_path: str | Path,
        profile_path: str | Path,
        *,
        model_name: str = "MachinePulse-LSTM-Autoencoder",
        model_version: str = "1",
    ) -> InferenceEngine:
        """Restore the checkpoint, fitted scaler, and versioned feature contract."""
        checkpoint = torch.load(model_path, map_location="cpu", weights_only=True)
        profile = json.loads(Path(profile_path).read_text(encoding="utf-8"))
        model = LSTMAutoencoder(
            input_size=int(checkpoint["input_size"]),
            hidden_size=int(checkpoint["hidden_size"]),
            latent_size=int(checkpoint["latent_size"]),
            num_layers=int(checkpoint["num_layers"]),
            dropout=float(checkpoint["dropout"]),
        )
        model.load_state_dict(checkpoint["state_dict"])
        return cls(
            model=model,
            scaler=joblib.load(scaler_path),
            threshold=float(checkpoint["threshold"]),
            feature_names=list(profile["feature_names"]),
            analog_features=list(profile["analog_features"]),
            sequence_length=int(profile["sequence_length"]),
            model_name=model_name,
            model_version=model_version,
        )

    def _validate_shape(self, values: np.ndarray) -> None:
        expected = (self.sequence_length, len(self.feature_names))
        if values.ndim != 3 or tuple(values.shape[1:]) != expected:
            raise ValueError(
                "instances must have shape "
                f"(batch, {self.sequence_length}, {len(self.feature_names)}); "
                f"received {tuple(values.shape)}"
            )
        if not np.isfinite(values).all():
            raise ValueError("instances must contain only finite numeric values")

    def scale(self, values: np.ndarray, *, already_scaled: bool) -> np.ndarray:
        """Validate and, when necessary, apply the Phase 1 analog scaler."""
        values = np.asarray(values, dtype=np.float32)
        self._validate_shape(values)
        scaled = values.copy()
        if not already_scaled:
            analog = scaled[:, :, self._analog_indices]
            flat = analog.reshape(-1, len(self._analog_indices))
            scaled[:, :, self._analog_indices] = self.scaler.transform(flat).reshape(analog.shape)
        return scaled

    def predict(self, values: np.ndarray, *, already_scaled: bool = False) -> PredictionBatch:
        """Return anomaly scores and thresholded decisions for a batch."""
        scaled = self.scale(values, already_scaled=already_scaled)
        dataset = TensorDataset(torch.from_numpy(scaled))
        loader = DataLoader(dataset, batch_size=self.batch_size, shuffle=False, num_workers=0)
        score_batches: list[np.ndarray] = []
        with torch.inference_mode():
            for (batch,) in loader:
                reconstruction = self.model(batch)
                errors = torch.mean((reconstruction - batch) ** 2, dim=(1, 2))
                score_batches.append(errors.numpy())
        scores = np.concatenate(score_batches).astype(np.float64)
        return PredictionBatch(
            scores=scores,
            anomalies=scores >= self.threshold,
            scaled_values=scaled,
        )
