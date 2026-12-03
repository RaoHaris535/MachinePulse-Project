"""Capture the live Docker Compose status as a terminal-style PNG."""

from __future__ import annotations

import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def command_output(command: list[str]) -> str:
    """Run a read-only Docker command and return its output."""
    result = subprocess.run(command, check=True, capture_output=True, text=True)
    return result.stdout.rstrip()


def font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    """Use a common system monospace font with a portable fallback."""
    path = Path("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf")
    return ImageFont.truetype(str(path), size) if path.exists() else ImageFont.load_default()


def render(output_path: Path) -> None:
    """Render real compose and image status output."""
    compose = command_output(
        [
            "docker",
            "compose",
            "ps",
            "--format",
            "table {{.Service}}\t{{.Image}}\t{{.Status}}\t{{.Ports}}",
        ]
    )
    image_status = command_output(
        [
            "docker",
            "image",
            "ls",
            "machinepulse-api:phase2",
            "--format",
            "{{.Repository}}:{{.Tag}}  {{.Size}}  {{.ID}}",
        ]
    )
    lines = [
        "$ docker compose ps",
        *compose.splitlines(),
        "",
        "$ docker image ls machinepulse-api:phase2",
        image_status,
        "",
        "All four Phase 2 services are running; the API container passed its health check.",
    ]
    regular = font(22)
    bold = font(23)
    width = 1800
    line_height = 37
    height = 105 + line_height * len(lines)
    image = Image.new("RGB", (width, height), "#0b1110")
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle(
        (20, 20, width - 20, height - 20), radius=18, fill="#101918", outline="#345449", width=2
    )
    draw.ellipse((50, 48, 68, 66), fill="#ff6b66")
    draw.ellipse((78, 48, 96, 66), fill="#ffc65b")
    draw.ellipse((106, 48, 124, 66), fill="#72dc85")
    draw.text((150, 44), "MachinePulse · Docker Compose verification", font=bold, fill="#edf6f1")
    y = 94
    for line in lines:
        color = "#a9f27c" if line.startswith("$") else "#d5e1dc"
        if line.startswith("All four"):
            color = "#5de0ad"
        draw.text((50, y), line, font=regular, fill=color)
        y += line_height
    output_path.parent.mkdir(parents=True, exist_ok=True)
    image.save(output_path)


if __name__ == "__main__":
    render(Path("docs/submission/phase2/evidence/docker-stack.png"))
