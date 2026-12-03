"""Unit tests for the Phase 1 failure classifier serving adapter."""

from pathlib import Path

import joblib
import numpy as np

from machinepulse.api.inference import FailureClassifier


class ProbabilityModel:
    """Small deterministic stand-in for a binary sklearn classifier."""

    def predict_proba(self, values: np.ndarray) -> np.ndarray:
        probabilities = np.clip(values[:, 0], 0.0, 1.0)
        return np.column_stack((1.0 - probabilities, probabilities))


def test_failure_classifier_aggregates_maximum_row_probability() -> None:
    classifier = FailureClassifier(
        model=ProbabilityModel(),
        threshold=0.8,
        feature_names=["sensor", "state"],
    )
    values = np.asarray([[[0.2, 0.0], [0.9, 1.0]], [[0.1, 0.0], [0.4, 1.0]]])

    result = classifier.predict(values)

    assert np.allclose(result.probabilities, [0.9, 0.4])
    assert result.warnings.tolist() == [True, False]


def test_failure_classifier_restores_phase1_bundle(tmp_path: Path) -> None:
    artifact = tmp_path / "baseline.joblib"
    joblib.dump(
        {
            "model": ProbabilityModel(),
            "features": ["sensor", "state"],
            "threshold": 0.75,
        },
        artifact,
    )

    classifier = FailureClassifier.from_artifact(artifact)

    assert classifier.feature_names == ["sensor", "state"]
    assert classifier.threshold == 0.75
