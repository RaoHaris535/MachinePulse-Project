"""Tests for production drift monitoring."""

import numpy as np

from machinepulse.monitoring.drift import DriftMonitor, population_stability_index


def _profile() -> dict[str, object]:
    return {
        "features": [
            {
                "name": "sensor",
                "bin_edges": [-1e30, 0.0, 1e30],
                "probabilities": [0.5, 0.5],
            }
        ]
    }


def test_population_stability_index_is_zero_for_matching_distributions() -> None:
    assert population_stability_index(np.array([0.5, 0.5]), np.array([0.5, 0.5])) == 0.0


def test_drift_monitor_detects_shift_after_minimum_rows() -> None:
    monitor = DriftMonitor(_profile(), minimum_rows=4, psi_threshold=0.2)
    first = monitor.update(np.array([[[-1.0]], [[1.0]]]))
    assert first["status"] == "insufficient_data"

    shifted = monitor.update(np.array([[[2.0]], [[3.0]], [[4.0]], [[5.0]]]))
    assert shifted["status"] == "drift_detected"
    assert shifted["drifted_features"] == ["sensor"]
