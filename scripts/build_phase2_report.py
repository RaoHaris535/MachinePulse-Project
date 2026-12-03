"""Build the four-page MachinePulse Phase 2 implementation report."""

from __future__ import annotations

import argparse
from io import BytesIO
from pathlib import Path

from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    HRFlowable,
    Image,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

ROOT = Path(__file__).resolve().parents[1]
PHASE2 = ROOT / "docs" / "submission" / "phase2"
EVIDENCE = PHASE2 / "evidence"
NAVY = colors.HexColor("#07100E")
FOREST = colors.HexColor("#10241F")
SLATE = colors.HexColor("#334155")
MUTED = colors.HexColor("#64748B")
LIGHT = colors.HexColor("#DCE7E2")
PALE = colors.HexColor("#F2F7F4")
GREEN = colors.HexColor("#5DBA68")
MINT = colors.HexColor("#159B70")
AMBER = colors.HexColor("#C77A16")


def styles() -> dict[str, ParagraphStyle]:
    """Return the compact report typography system."""
    sample = getSampleStyleSheet()
    return {
        "title": ParagraphStyle(
            "Title",
            parent=sample["Title"],
            fontName="Helvetica-Bold",
            fontSize=27,
            leading=31,
            textColor=NAVY,
            alignment=TA_LEFT,
            spaceAfter=7,
        ),
        "subtitle": ParagraphStyle(
            "Subtitle",
            parent=sample["Normal"],
            fontSize=11.5,
            leading=16,
            textColor=SLATE,
            spaceAfter=12,
        ),
        "h1": ParagraphStyle(
            "H1",
            parent=sample["Heading1"],
            fontName="Helvetica-Bold",
            fontSize=18,
            leading=22,
            textColor=NAVY,
            spaceAfter=8,
        ),
        "h2": ParagraphStyle(
            "H2",
            parent=sample["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=11.5,
            leading=14,
            textColor=MINT,
            spaceBefore=6,
            spaceAfter=4,
        ),
        "body": ParagraphStyle(
            "Body",
            parent=sample["BodyText"],
            fontSize=8.9,
            leading=12.8,
            textColor=SLATE,
            spaceAfter=5,
        ),
        "small": ParagraphStyle(
            "Small",
            parent=sample["BodyText"],
            fontSize=7.8,
            leading=10.4,
            textColor=MUTED,
            spaceAfter=3,
        ),
        "caption": ParagraphStyle(
            "Caption",
            parent=sample["BodyText"],
            fontName="Helvetica-Oblique",
            fontSize=7.3,
            leading=9.5,
            textColor=MUTED,
            alignment=TA_CENTER,
            spaceBefore=3,
            spaceAfter=5,
        ),
        "link": ParagraphStyle(
            "Link",
            parent=sample["BodyText"],
            fontSize=8,
            leading=10.7,
            textColor=MINT,
            spaceAfter=3,
        ),
        "code": ParagraphStyle(
            "Code",
            parent=sample["Code"],
            fontName="Courier",
            fontSize=7.3,
            leading=9.8,
            textColor=colors.white,
            backColor=NAVY,
            borderPadding=7,
            spaceBefore=3,
            spaceAfter=6,
        ),
        "metric": ParagraphStyle(
            "Metric",
            parent=sample["BodyText"],
            fontName="Helvetica-Bold",
            fontSize=10,
            leading=13,
            textColor=NAVY,
            alignment=TA_CENTER,
        ),
    }


def scaled_image(path: Path, width: float, crop=None) -> Image:  # noqa: ANN001
    """Create a sharp ReportLab image with optional pixel crop."""
    with PILImage.open(path) as source:
        image = source.convert("RGB")
        if crop is not None:
            image = image.crop(crop)
        pixel_width, pixel_height = image.size
        buffer = BytesIO()
        image.save(buffer, format="PNG", optimize=True)
    buffer.seek(0)
    return Image(buffer, width=width, height=width * pixel_height / pixel_width)


def header_footer(canvas, document) -> None:  # noqa: ANN001
    """Draw stable report chrome and page numbers."""
    canvas.saveState()
    page_width, page_height = letter
    canvas.setFillColor(NAVY)
    canvas.rect(0, page_height - 0.28 * inch, page_width, 0.28 * inch, fill=1, stroke=0)
    canvas.setFillColor(colors.white)
    canvas.setFont("Helvetica-Bold", 7.4)
    canvas.drawString(0.56 * inch, page_height - 0.19 * inch, "MACHINEPULSE / PHASE 2")
    canvas.setStrokeColor(LIGHT)
    canvas.line(0.56 * inch, 0.46 * inch, page_width - 0.56 * inch, 0.46 * inch)
    canvas.setFillColor(MUTED)
    canvas.setFont("Helvetica", 7.3)
    canvas.drawString(0.56 * inch, 0.27 * inch, "Production ML service and MLOps delivery")
    canvas.drawRightString(page_width - 0.56 * inch, 0.27 * inch, f"Page {document.page}")
    canvas.restoreState()


def metric_cards(report_styles: dict[str, ParagraphStyle]) -> Table:
    """Summarize completion evidence in compact cards."""
    cards = [
        Paragraph("29<br/><font size='7'>pytest tests</font>", report_styles["metric"]),
        Paragraph("4<br/><font size='7'>Compose services</font>", report_styles["metric"]),
        Paragraph("100%<br/><font size='7'>CI jobs passed</font>", report_styles["metric"]),
        Paragraph("15<br/><font size='7'>monitored features</font>", report_styles["metric"]),
    ]
    table = Table([cards], colWidths=[1.58 * inch] * 4)
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), PALE),
                ("BOX", (0, 0), (-1, -1), 0.6, LIGHT),
                ("INNERGRID", (0, 0), (-1, -1), 0.6, colors.white),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    return table


def build_report(output: Path, api_url: str, ui_url: str) -> None:
    """Create the required four-page Phase 2 report."""
    report_styles = styles()
    output.parent.mkdir(parents=True, exist_ok=True)
    document = SimpleDocTemplate(
        output.as_posix(),
        pagesize=letter,
        rightMargin=0.56 * inch,
        leftMargin=0.56 * inch,
        topMargin=0.52 * inch,
        bottomMargin=0.61 * inch,
        title="MachinePulse Phase 2 Implementation Report",
        author="Rao Haris",
        subject="MLOps Phase 2 submission",
    )
    story = []

    story.extend(
        [
            Spacer(1, 0.1 * inch),
            Paragraph("MachinePulse", report_styles["title"]),
            Paragraph(
                "Phase 2 implementation report - containerized, monitored, and automated "
                "predictive-maintenance inference",
                report_styles["subtitle"],
            ),
            HRFlowable(width="100%", thickness=2, color=MINT, spaceAfter=10),
            Paragraph("Production outcome", report_styles["h1"]),
            Paragraph(
                "Phase 2 wraps the registered Phase 1 LSTM Autoencoder in a validated FastAPI "
                "service, packages it as a non-root Docker image, automates test and image "
                "delivery with GitHub Actions, exposes Prometheus/Grafana monitoring, and adds "
                "manual, scheduled, and drift-triggered retraining hooks.",
                report_styles["body"],
            ),
            metric_cards(report_styles),
            Paragraph("Project links", report_styles["h2"]),
            Paragraph(
                "<b>GitHub:</b> <link href='https://github.com/RaoHaris535/"
                "MachinePulse-Project'>github.com/RaoHaris535/MachinePulse-Project</link>",
                report_styles["link"],
            ),
            Paragraph(
                "<b>DagsHub / MLflow:</b> <link href='https://dagshub.com/RaoHaris535/"
                "MachinePulse-Project'>dagshub.com/RaoHaris535/MachinePulse-Project</link>",
                report_styles["link"],
            ),
            Paragraph(
                f"<b>Live API:</b> <link href='{api_url}'>{api_url}</link>",
                report_styles["link"],
            ),
            Paragraph(
                f"<b>Live dashboard:</b> <link href='{ui_url}'>{ui_url}</link>",
                report_styles["link"],
            ),
            Paragraph("Architecture", report_styles["h2"]),
            scaled_image(PHASE2 / "architecture.png", 6.45 * inch),
            Paragraph(
                "GitHub delivers code and images; Render restores DVC artifacts and serves "
                "inference; Vercel provides the UI; Prometheus, Grafana, logs, and PSI close "
                "the operational feedback loop.",
                report_styles["caption"],
            ),
            PageBreak(),
        ]
    )

    story.extend(
        [
            Spacer(1, 0.1 * inch),
            Paragraph("API, containerization, and delivery", report_styles["h1"]),
            Paragraph("Inference server", report_styles["h2"]),
            Paragraph(
                "The `/predict` endpoint accepts up to 128 one-hour windows, each shaped 12 x "
                "15 in the versioned feature order. Raw inputs reuse the fitted Phase 1 scaler; "
                "the response includes reconstruction score, threshold, decision, model "
                "version, request ID, and drift summary. `/health`, `/model`, `/metrics`, and a "
                "protected `/retrain` endpoint complete the service contract.",
                report_styles["body"],
            ),
            Paragraph("Container design", report_styles["h2"]),
            Paragraph(
                "The slim runtime installs only serving dependencies, runs as an unprivileged "
                "user, and contains no data or weights. On cold start it reads the directory "
                "hashes in `dvc.lock`, downloads only the model and scaler from DagsHub, and "
                "verifies every MD5 before Uvicorn starts. Docker Compose adds the static UI, "
                "Prometheus, and provisioned Grafana dashboard with one command.",
                report_styles["body"],
            ),
            Paragraph("Continuous integration and delivery", report_styles["h2"]),
            Paragraph(
                "Every main-branch push runs Ruff, JavaScript syntax checking, and the full 29-"
                "test suite. A clean Buildx build then publishes `latest` and commit-SHA tags to "
                "GHCR. The deployment job supports Render and Vercel hooks; both providers can "
                "also redeploy automatically from their connected configuration.",
                report_styles["body"],
            ),
            scaled_image(EVIDENCE / "github-actions.png", 6.45 * inch, crop=(0, 145, 1600, 820)),
            Paragraph(
                "GitHub Actions run 47028739741: lint/test, image build/publish, and deployment "
                "jobs all completed successfully.",
                report_styles["caption"],
            ),
            Paragraph(
                "uv run ruff check .\nuv run pytest -q\ndocker compose up --build",
                report_styles["code"],
            ),
            PageBreak(),
        ]
    )

    story.extend(
        [
            Spacer(1, 0.1 * inch),
            Paragraph("Service health, drift, and retraining", report_styles["h1"]),
            Paragraph("Monitoring implementation", report_styles["h2"]),
            Paragraph(
                "Prometheus records endpoint/status request totals, latency histograms, model "
                "readiness, prediction decisions, maximum PSI, and drifted-feature count. "
                "Grafana is provisioned from source control. Structured JSON logs add request "
                "IDs, latency, batch size, anomaly count, and drift status for each call.",
                report_styles["body"],
            ),
            scaled_image(EVIDENCE / "grafana-monitoring.png", 6.45 * inch, crop=(0, 0, 1600, 560)),
            Paragraph(
                "Real sample traffic: healthy model, request rate and p95 latency, 11 anomaly "
                "decisions, PSI 27.6, and 14 shifted features.",
                report_styles["caption"],
            ),
            Paragraph("Drift and retraining", report_styles["h2"]),
            Paragraph(
                "A bounded rolling sample is compared with the committed training profile. "
                "Per-feature population stability index (PSI) at or above 0.2 flags drift. The "
                "high value in the screenshot is deliberate: repeated all-zero test windows "
                "prove that the monitor reacts to an obvious distribution shift.",
                report_styles["body"],
            ),
            Paragraph(
                "The retraining workflow accepts manual, monthly schedule, and protected "
                "repository-dispatch triggers. It pulls DVC data, reproduces the LSTM stage, "
                "logs and registers through remote MLflow, pushes new DVC artifacts, and records "
                "a changed lockfile. No training occurs inside the web request process.",
                report_styles["body"],
            ),
            scaled_image(EVIDENCE / "docker-stack.png", 6.45 * inch),
            Paragraph(
                "Verified local stack: all four containers running, with the API reporting "
                "healthy through its Docker health check.",
                report_styles["caption"],
            ),
            PageBreak(),
        ]
    )

    story.extend(
        [
            Spacer(1, 0.1 * inch),
            Paragraph("Cloud deployment and project summary", report_styles["h1"]),
            Paragraph("Render API and Vercel dashboard", report_styles["h2"]),
            Paragraph(
                "Render builds the versioned Dockerfile, injects DagsHub credentials only at "
                "runtime, restores DVC artifacts, and validates `/health` before routing "
                "traffic. Vercel serves a responsive static dashboard that calls the Render API "
                "directly and displays readiness, model version, threshold, drift status, and "
                "live predictions.",
                report_styles["body"],
            ),
            scaled_image(EVIDENCE / "local-dashboard.png", 6.45 * inch, crop=(190, 0, 1410, 1000)),
            Paragraph(
                "Operations UI connected to the healthy API and displaying model v1, active "
                "drift, the validation threshold, and the live-prediction control.",
                report_styles["caption"],
            ),
            Paragraph("Whole-project summary", report_styles["h2"]),
            Paragraph(
                "MachinePulse now spans official-source data ingestion, validation, DVC "
                "versioning, chronological preprocessing, baseline and LSTM evaluation, remote "
                "MLflow tracking and registration, production inference, container orchestration, "
                "CI/CD, cloud delivery, and observable model health. Raw data, processed data, "
                "credentials, and weights remain outside Git and outside the submission ZIP.",
                report_styles["body"],
            ),
            Paragraph("Reproducibility and limitations", report_styles["h2"]),
            Paragraph(
                "Training remains reproducible through `dvc repro`; serving remains reproducible "
                "through the locked image dependencies and DVC hashes. Render free instances may "
                "cold-start, and the intentionally honest Phase 1 limitation remains: anomaly "
                "ranking transfers well to the held-out failure period, but the fixed validation "
                "threshold is not perfectly calibrated under temporal shift.",
                report_styles["body"],
            ),
            Paragraph(
                "<b>Final verification:</b> 29 tests passed; Ruff passed; DVC pipeline current; "
                "DVC remote synchronized; CI/CD successful; four Compose services healthy; live "
                "API and dashboard checked after deployment.",
                report_styles["body"],
            ),
        ]
    )
    document.build(story, onFirstPage=header_footer, onLaterPages=header_footer)


def main() -> None:
    """Parse links and build the stable submission artifact."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--api-url", default="https://machinepulse-api.onrender.com")
    parser.add_argument("--ui-url", default="https://machinepulse-project.vercel.app")
    parser.add_argument(
        "--output",
        type=Path,
        default=PHASE2 / "MachinePulse-Phase2-Report.pdf",
    )
    arguments = parser.parse_args()
    build_report(arguments.output, arguments.api_url, arguments.ui_url)


if __name__ == "__main__":
    main()
