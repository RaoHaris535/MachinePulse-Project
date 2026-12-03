"""Create the Phase 2 submission ZIP from tracked, non-sensitive project files."""

from __future__ import annotations

import argparse
import subprocess
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FORBIDDEN_PARTS = {".git", ".venv", "venv", "__pycache__", ".pytest_cache", ".ruff_cache"}
FORBIDDEN_NAMES = {".env", ".dvc/config.local"}


def tracked_files() -> list[Path]:
    """Use Git as the allowlist so ignored data, weights, and secrets never enter the ZIP."""
    result = subprocess.run(
        ["git", "ls-files", "-z"],
        cwd=ROOT,
        check=True,
        capture_output=True,
    )
    return [Path(value.decode()) for value in result.stdout.split(b"\0") if value]


def validate_member(path: Path) -> None:
    """Reject any tracked path that violates the submission exclusions."""
    normalized = path.as_posix()
    if normalized in FORBIDDEN_NAMES or FORBIDDEN_PARTS.intersection(path.parts):
        raise ValueError(f"Forbidden submission member: {normalized}")
    if path.parts and path.parts[0] in {"data", "models"} and path.name != ".gitkeep":
        raise ValueError(f"Raw data or model artifact would enter submission: {normalized}")


def build_archive(group_roll_numbers: str, output: Path | None = None) -> Path:
    """Write the complete tracked project under one top-level folder."""
    safe_roll_numbers = group_roll_numbers.strip().replace(" ", "_").replace("/", "-")
    if not safe_roll_numbers:
        raise ValueError("At least one group roll number is required")
    output = output or ROOT / "submissions" / f"{safe_roll_numbers}_Phase2.zip"
    output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for relative in tracked_files():
            validate_member(relative)
            source = ROOT / relative
            if source.is_file():
                archive.write(source, Path("MachinePulse_Project") / relative)
    return output


def main() -> None:
    """Build the archive named according to the course convention."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--roll-numbers", required=True, help="Example: 21F-1234_21F-5678")
    parser.add_argument("--output", type=Path)
    arguments = parser.parse_args()
    archive = build_archive(arguments.roll_numbers, arguments.output)
    print(archive)


if __name__ == "__main__":
    main()
