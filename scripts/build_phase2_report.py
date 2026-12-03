"""Build the four-page MachinePulse Phase 2 implementation report."""

from __future__ import annotations

import argparse
from io import BytesIO
from pathlib import Path

from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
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
)

ROOT = Path(__file__).resolve().parents[1]
PHASE2 = ROOT / "docs" / "submission" / "phase2"
EVIDENCE = PHASE2 / "evidence"
BLACK = colors.black
GROUP_ROLL_NUMBERS = "23L-0807, 23L-0989, 23L-0695"


def styles() -> dict[str, ParagraphStyle]:
    """Return a plain black-and-white student report typography system."""
    sample = getSampleStyleSheet()
    return {
        "title": ParagraphStyle(
            "Title",
            parent=sample["Title"],
            fontName="Times-Bold",
            fontSize=22,
            leading=26,
            textColor=BLACK,
            alignment=TA_CENTER,
            spaceAfter=8,
        ),
        "subtitle": ParagraphStyle(
            "Subtitle",
            parent=sample["Normal"],
            fontName="Times-Roman",
            fontSize=11,
            leading=15,
            textColor=BLACK,
            alignment=TA_CENTER,
            spaceAfter=8,
        ),
        "h1": ParagraphStyle(
            "H1",
            parent=sample["Heading1"],
            fontName="Times-Bold",
            fontSize=16,
            leading=20,
            textColor=BLACK,
            spaceAfter=8,
        ),
        "h2": ParagraphStyle(
            "H2",
            parent=sample["Heading2"],
            fontName="Times-Bold",
            fontSize=12,
            leading=15,
            textColor=BLACK,
            spaceBefore=6,
            spaceAfter=4,
        ),
        "body": ParagraphStyle(
            "Body",
            parent=sample["BodyText"],
            fontName="Times-Roman",
            fontSize=9.5,
            leading=13.2,
            textColor=BLACK,
            spaceAfter=5,
        ),
        "small": ParagraphStyle(
            "Small",
            parent=sample["BodyText"],
            fontName="Times-Roman",
            fontSize=8.5,
            leading=11,
            textColor=BLACK,
            spaceAfter=3,
        ),
        "caption": ParagraphStyle(
            "Caption",
            parent=sample["BodyText"],
            fontName="Times-Italic",
            fontSize=8,
            leading=10,
            textColor=BLACK,
            alignment=TA_CENTER,
            spaceBefore=3,
            spaceAfter=5,
        ),
        "link": ParagraphStyle(
            "Link",
            parent=sample["BodyText"],
            fontName="Times-Roman",
            fontSize=8.5,
            leading=11,
            textColor=BLACK,
            spaceAfter=3,
        ),
        "code": ParagraphStyle(
            "Code",
            parent=sample["Code"],
            fontName="Courier",
            fontSize=8,
            leading=10.5,
            textColor=BLACK,
            borderColor=BLACK,
            borderWidth=0.5,
            borderPadding=6,
            spaceBefore=3,
            spaceAfter=6,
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
    """Draw a simple black footer and page number."""
    canvas.saveState()
    page_width, _ = letter
    canvas.setFillColor(BLACK)
    canvas.setStrokeColor(BLACK)
    canvas.line(0.56 * inch, 0.44 * inch, page_width - 0.56 * inch, 0.44 * inch)
    canvas.setFont("Times-Roman", 8)
    canvas.drawString(0.56 * inch, 0.27 * inch, GROUP_ROLL_NUMBERS)
    canvas.drawRightString(page_width - 0.56 * inch, 0.27 * inch, f"Page {document.page}")
    canvas.restoreState()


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
        author=GROUP_ROLL_NUMBERS,
        subject="MLOps Phase 2 submission",
    )
    story = []

    story.extend(
        [
            Spacer(1, 0.18 * inch),
            Paragraph("MachinePulse Phase 2 Report", report_styles["title"]),
            Paragraph(
                "MLOps Project: Predictive maintenance using the MetroPT-3 dataset",
                report_styles["subtitle"],
            ),
            Paragraph(f"<b>Group members:</b> {GROUP_ROLL_NUMBERS}", report_styles["subtitle"]),
            HRFlowable(width="100%", thickness=0.7, color=BLACK, spaceAfter=10),
            Paragraph("1. Project overview", report_styles["h1"]),
            Paragraph(
                "MachinePulse is a predictive-maintenance project based on the MetroPT-3 air "
                "compressor sensor dataset. In Phase 1 we created a reproducible DVC pipeline, "
                "trained a logistic-regression baseline and an LSTM Autoencoder, and tracked "
                "the experiments in MLflow. In Phase 2 we served the registered model through "
                "FastAPI, containerized the complete stack, added CI/CD and monitoring, and "
                "deployed the API and dashboard to the cloud.",
                report_styles["body"],
            ),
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
            Paragraph("System architecture", report_styles["h2"]),
            scaled_image(PHASE2 / "architecture.png", 6.45 * inch),
            Paragraph(
                "The main flow is GitHub to Render for the API and GitHub to Vercel for the "
                "dashboard. DagsHub stores DVC artifacts and MLflow runs. Prometheus, Grafana, "
                "structured logs, and PSI values are used for monitoring.",
                report_styles["caption"],
            ),
            PageBreak(),
        ]
    )

    story.extend(
        [
            Spacer(1, 0.1 * inch),
            Paragraph("2. API, containers, and CI/CD", report_styles["h1"]),
            Paragraph("FastAPI inference server", report_styles["h2"]),
            Paragraph(
                "The `/predict` endpoint serves LSTM anomaly detection for one-hour windows "
                "shaped 12 x 15. `/predict/failure` serves the Phase 1 Logistic Regression "
                "classifier and aggregates the maximum five-minute probability into a window "
                "risk. Responses include scores, thresholds, decisions, model versions, and "
                "request IDs. `/health`, `/model`, `/metrics`, and protected `/retrain` complete "
                "the service contract.",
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
                "Every push to the main branch runs Ruff, checks the frontend JavaScript, and "
                "runs all 34 tests. GitHub Actions also builds the Docker image and publishes "
                "the latest and commit-SHA tags to GitHub Container Registry. The final job "
                "confirms the cloud deployment configuration.",
                report_styles["body"],
            ),
            scaled_image(EVIDENCE / "github-actions.png", 6.45 * inch, crop=(0, 145, 1600, 820)),
            Paragraph(
                "GitHub Actions run 47040472998: lint/test, image build/publish, and deployment "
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
            Paragraph("3. Monitoring, drift, and retraining", report_styles["h1"]),
            Paragraph("Monitoring implementation", report_styles["h2"]),
            Paragraph(
                "Prometheus records request totals, latency, both model readiness states, "
                "anomaly-score histograms, failure-risk histograms, decisions, maximum PSI, and "
                "drifted-feature count. Grafana is provisioned from source control. Structured "
                "JSON logs add request IDs, latency, batch size, and drift status.",
                report_styles["body"],
            ),
            scaled_image(EVIDENCE / "grafana-monitoring.png", 6.45 * inch, crop=(0, 0, 1600, 560)),
            Paragraph(
                "Real sample traffic: healthy model, request rate, p95 latency, anomaly-score "
                "distribution, failure classifications, PSI, and shifted-feature count.",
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
            Paragraph("4. Cloud deployment and conclusion", report_styles["h1"]),
            Paragraph("Render API and Vercel dashboard", report_styles["h2"]),
            Paragraph(
                "Render builds the versioned Dockerfile, injects DagsHub credentials only at "
                "runtime, restores DVC artifacts, and validates `/health` before routing "
                "traffic. Vercel serves a responsive static dashboard that calls the Render API "
                "directly and displays readiness, model versions, sensor traces, drift status, "
                "and live anomaly and failure predictions.",
                report_styles["body"],
            ),
            scaled_image(
                EVIDENCE / "live-dashboard.png",
                5.75 * inch,
                crop=(0, 520, 1462, 1750),
            ),
            Paragraph(
                "Public Vercel UI connected to the healthy Render API and displaying sensor "
                "traces, LSTM anomaly output, Logistic Regression failure risk, thresholds, and "
                "drift state.",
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
                "<b>Final verification:</b> 34 tests passed; Ruff passed; DVC pipeline current; "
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
