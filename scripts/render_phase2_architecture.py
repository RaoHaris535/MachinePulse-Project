"""Render the Phase 2 production architecture as PNG and SVG."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
from matplotlib import pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402

BACKGROUND = "#07100e"
PANEL = "#10241f"
LINE = "#4f7465"
TEXT = "#edf6f1"
MUTED = "#91a99f"
GREEN = "#a9f27c"
MINT = "#5de0ad"
AMBER = "#ffc86b"


def box(axis, x, y, width, height, title, lines, *, accent=MINT):
    """Draw one labeled service boundary."""
    patch = FancyBboxPatch(
        (x, y),
        width,
        height,
        boxstyle="round,pad=0.015,rounding_size=0.018",
        linewidth=1.4,
        edgecolor=accent,
        facecolor=PANEL,
        zorder=2,
    )
    axis.add_patch(patch)
    axis.text(x + 0.025, y + height - 0.055, title, color=accent, fontsize=14, weight="bold")
    for index, line in enumerate(lines):
        axis.text(
            x + 0.025,
            y + height - 0.105 - index * 0.038,
            line,
            color=TEXT if index == 0 else MUTED,
            fontsize=9.5,
        )
    return patch


def arrow(axis, start, end, label, *, color=LINE, bend=0.0, dashed=False):
    """Draw a directional connection with a compact label."""
    connection = f"arc3,rad={bend}"
    patch = FancyArrowPatch(
        start,
        end,
        arrowstyle="-|>",
        mutation_scale=13,
        linewidth=1.4,
        color=color,
        connectionstyle=connection,
        linestyle="--" if dashed else "-",
        zorder=1,
    )
    axis.add_patch(patch)
    midpoint = ((start[0] + end[0]) / 2, (start[1] + end[1]) / 2)
    axis.text(
        midpoint[0],
        midpoint[1] + (0.025 if bend >= 0 else -0.03),
        label,
        ha="center",
        va="center",
        color=MUTED,
        fontsize=8,
        bbox={"boxstyle": "round,pad=.25", "facecolor": BACKGROUND, "edgecolor": "none"},
        zorder=3,
    )


def render(output_directory: Path) -> None:
    """Write both raster and vector architecture artifacts."""
    output_directory.mkdir(parents=True, exist_ok=True)
    figure, axis = plt.subplots(figsize=(16, 9), facecolor=BACKGROUND)
    axis.set_facecolor(BACKGROUND)
    axis.set_xlim(0, 1)
    axis.set_ylim(0, 1)
    axis.axis("off")

    axis.text(
        0.05, 0.94, "MachinePulse · Production Architecture", color=TEXT, fontsize=24, weight="bold"
    )
    axis.text(
        0.05,
        0.90,
        "Versioned data and models flow into a monitored container with "
        "automated delivery and retraining.",
        color=MUTED,
        fontsize=11,
    )

    box(
        axis,
        0.05,
        0.57,
        0.21,
        0.24,
        "GitHub",
        [
            "Source repository",
            "pytest + Ruff",
            "Docker build → GHCR",
            "Deploy and retrain workflows",
        ],
        accent=GREEN,
    )
    box(
        axis,
        0.05,
        0.17,
        0.21,
        0.24,
        "DagsHub",
        [
            "DVC remote storage",
            "MetroPT-3 + model artifacts",
            "MLflow experiment tracking",
            "Model Registry · Staging",
        ],
        accent=AMBER,
    )
    box(
        axis,
        0.39,
        0.49,
        0.25,
        0.33,
        "Render · API Container",
        [
            "FastAPI /predict /health",
            "LSTM Autoencoder v1",
            "DVC-hash artifact restore",
            "Structured JSON request logs",
            "Rolling PSI drift monitor",
            "Protected retraining hook",
        ],
        accent=MINT,
    )
    box(
        axis,
        0.74,
        0.59,
        0.21,
        0.22,
        "Vercel",
        [
            "Static operations dashboard",
            "Health and model contract",
            "Live inference requests",
            "CORS-secured API client",
        ],
        accent=GREEN,
    )
    box(
        axis,
        0.74,
        0.20,
        0.21,
        0.24,
        "Observability",
        [
            "Prometheus metrics",
            "Latency and error rates",
            "Prediction decisions + PSI",
            "Grafana dashboard + logs",
        ],
        accent=AMBER,
    )

    arrow(axis, (0.26, 0.69), (0.39, 0.69), "image / deploy", color=GREEN)
    arrow(axis, (0.26, 0.34), (0.39, 0.55), "model + scaler", color=AMBER, bend=-0.1)
    arrow(axis, (0.74, 0.69), (0.64, 0.69), "REST /predict", color=MINT)
    arrow(axis, (0.64, 0.53), (0.74, 0.35), "metrics + logs", color=AMBER, bend=0.08)
    arrow(
        axis,
        (0.74, 0.28),
        (0.26, 0.62),
        "drift-triggered retraining",
        color=GREEN,
        bend=-0.22,
        dashed=True,
    )
    arrow(axis, (0.16, 0.57), (0.16, 0.41), "DVC + MLflow", color=LINE)

    axis.text(0.05, 0.075, "Request path", color=MINT, fontsize=9, weight="bold")
    axis.text(0.138, 0.075, "Vercel → Render → model decision", color=MUTED, fontsize=9)
    axis.text(0.43, 0.075, "Feedback path", color=AMBER, fontsize=9, weight="bold")
    axis.text(
        0.528,
        0.075,
        "Prometheus / logs → drift → GitHub Actions → DVC / MLflow",
        color=MUTED,
        fontsize=9,
    )

    figure.tight_layout(pad=0)
    figure.savefig(
        output_directory / "architecture.png", dpi=180, facecolor=BACKGROUND, bbox_inches="tight"
    )
    figure.savefig(output_directory / "architecture.svg", facecolor=BACKGROUND, bbox_inches="tight")
    plt.close(figure)


if __name__ == "__main__":
    render(Path("docs/submission/phase2"))
