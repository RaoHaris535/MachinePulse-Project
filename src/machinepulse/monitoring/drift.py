"""Lightweight population-stability monitoring for inference features."""

from __future__ import annotations

import json
from collections import deque
from pathlib import Path
from typing import Any

import numpy as np


def population_stability_index(
    expected: np.ndarray,
    observed: np.ndarray,
    *,
    epsilon: float = 1e-6,
) -> float:
    """Calculate PSI between two discrete probability distributions."""
    expected = np.clip(np.asarray(expected, dtype=float), epsilon, None)
    observed = np.clip(np.asarray(observed, dtype=float), epsilon, None)
    expected /= expected.sum()
    observed /= observed.sum()
    return float(np.sum((observed - expected) * np.log(observed / expected)))


class DriftMonitor:
    """Maintain a bounded rolling sample and compare it with training histograms."""

    def __init__(
        self,
        profile: dict[str, Any],
        *,
        minimum_rows: int = 120,
        maximum_rows: int = 6000,
        psi_threshold: float = 0.2,
    ) -> None:
        self.profile = profile
        self.minimum_rows = minimum_rows
        self.maximum_rows = maximum_rows
        self.psi_threshold = psi_threshold
        self._rows: deque[np.ndarray] = deque(maxlen=maximum_rows)

    @classmethod
    def from_path(cls, path: str | Path, **kwargs: Any) -> DriftMonitor:
        """Create a monitor from a versioned training reference profile."""
        profile = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls(profile, **kwargs)

    def update(self, scaled_values: np.ndarray) -> dict[str, object]:
        """Add inference rows and return the current drift summary."""
        flattened = np.asarray(scaled_values).reshape(-1, scaled_values.shape[-1])
        self._rows.extend(flattened)
        return self.summary()

    def summary(self) -> dict[str, object]:
        """Return PSI details or an insufficient-data status."""
        sample_rows = len(self._rows)
        if sample_rows < self.minimum_rows:
            return {
                "status": "insufficient_data",
                "sample_rows": sample_rows,
                "minimum_rows": self.minimum_rows,
                "drift_detected": False,
            }

        values = np.stack(self._rows)
        per_feature: dict[str, float] = {}
        for index, feature in enumerate(self.profile["features"]):
            counts, _ = np.histogram(values[:, index], bins=np.asarray(feature["bin_edges"]))
            observed = counts / max(counts.sum(), 1)
            per_feature[feature["name"]] = population_stability_index(
                np.asarray(feature["probabilities"]), observed
            )
        drifted = sorted(name for name, psi in per_feature.items() if psi >= self.psi_threshold)
        return {
            "status": "drift_detected" if drifted else "stable",
            "sample_rows": sample_rows,
            "psi_threshold": self.psi_threshold,
            "drift_detected": bool(drifted),
            "drifted_features": drifted,
            "maximum_psi": max(per_feature.values()),
            "feature_psi": per_feature,
        }
