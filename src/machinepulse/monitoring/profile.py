"""Build a compact drift-reference profile from DVC-managed training sequences."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from machinepulse.config import load_yaml


def build_reference_profile(
    sequence_path: str | Path,
    preprocess_config_path: str | Path,
    output_path: str | Path,
    *,
    bins: int = 10,
) -> dict[str, object]:
    """Persist training histograms without committing observations or model weights."""
    config = load_yaml(preprocess_config_path)
    features = list(config["preprocessing"]["analog_features"]) + list(
        config["preprocessing"]["digital_features"]
    )
    analog_features = list(config["preprocessing"]["analog_features"])
    with np.load(sequence_path) as archive:
        sequences = archive["X"]
    rows = sequences.reshape(-1, sequences.shape[-1])

    feature_profiles: list[dict[str, object]] = []
    for index, name in enumerate(features):
        column = rows[:, index]
        quantiles = np.quantile(column, np.linspace(0, 1, bins + 1))
        edges = np.unique(quantiles)
        if len(edges) < 3:
            lower = float(column.min()) - 0.5
            upper = float(column.max()) + 0.5
            edges = np.linspace(lower, upper, 3)
        edges[0] = -1e30
        edges[-1] = 1e30
        counts, _ = np.histogram(column, bins=edges)
        probabilities = counts / counts.sum()
        feature_profiles.append(
            {
                "name": name,
                "bin_edges": edges.tolist(),
                "probabilities": probabilities.tolist(),
            }
        )

    profile: dict[str, object] = {
        "schema_version": 1,
        "source": "DVC training sequences",
        "feature_names": features,
        "analog_features": analog_features,
        "sequence_length": int(sequences.shape[1]),
        "training_sequences": int(sequences.shape[0]),
        "features": feature_profiles,
    }
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(f"{json.dumps(profile, indent=2)}\n", encoding="utf-8")
    return profile


def main() -> None:
    """Build the configured production drift profile."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sequences", default="data/processed/sequences/train.npz")
    parser.add_argument("--preprocess-config", default="configs/preprocess.yaml")
    parser.add_argument("--output", default="configs/reference_profile.json")
    args = parser.parse_args()
    build_reference_profile(args.sequences, args.preprocess_config, args.output)


if __name__ == "__main__":
    main()
