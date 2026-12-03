"""Restore selected DVC artifacts directly from the DagsHub S3-compatible remote."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
from typing import Any

import boto3
import yaml


def object_key(md5: str) -> str:
    """Map a DVC MD5 hash to its remote cache key."""
    return f"files/md5/{md5[:2]}/{md5[2:]}"


def locked_output(lock: dict[str, Any], target: str) -> dict[str, Any]:
    """Find an output record in dvc.lock by its repository-relative path."""
    for stage in lock.get("stages", {}).values():
        for output in stage.get("outs", []):
            if output.get("path") == target:
                return output
    raise KeyError(f"DVC output is not present in dvc.lock: {target}")


def _download_bytes(client: Any, bucket: str, md5: str) -> bytes:
    response = client.get_object(Bucket=bucket, Key=object_key(md5))
    content = response["Body"].read()
    digest = hashlib.md5(content, usedforsecurity=False).hexdigest()
    expected = md5.removesuffix(".dir")
    if digest != expected:
        raise ValueError(f"Checksum mismatch for DVC object {md5}")
    return content


def restore_directory(client: Any, bucket: str, target: str, directory_hash: str) -> int:
    """Restore every file listed by a DVC directory manifest."""
    manifest = json.loads(_download_bytes(client, bucket, directory_hash))
    target_root = Path(target).resolve()
    restored = 0
    for item in manifest:
        relative = PurePosixPath(item["relpath"])
        if relative.is_absolute() or ".." in relative.parts:
            raise ValueError(f"Unsafe path in DVC directory manifest: {relative}")
        destination = target_root.joinpath(*relative.parts)
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(_download_bytes(client, bucket, item["md5"]))
        restored += 1
    return restored


def restore_targets(
    targets: list[str],
    *,
    lock_path: str | Path = "dvc.lock",
    client: Any | None = None,
) -> dict[str, int]:
    """Restore directory outputs using credentials supplied only at runtime."""
    lock = yaml.safe_load(Path(lock_path).read_text(encoding="utf-8"))
    bucket = os.getenv("DVC_S3_BUCKET", "dvc")
    if client is None:
        client = boto3.client(
            "s3",
            endpoint_url=os.getenv(
                "DVC_S3_ENDPOINT",
                "https://dagshub.com/RaoHaris535/MachinePulse-Project.s3",
            ),
            region_name=os.getenv("AWS_DEFAULT_REGION", "us-east-1"),
        )
    restored: dict[str, int] = {}
    for target in targets:
        output = locked_output(lock, target)
        directory_hash = output["md5"]
        if not directory_hash.endswith(".dir"):
            raise ValueError(f"Expected a directory DVC output for {target}")
        restored[target] = restore_directory(client, bucket, target, directory_hash)
        print(f"Restored {restored[target]} files to {target}")
    return restored


def main() -> None:
    """Restore command used by the production container entrypoint."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", action="append", required=True)
    parser.add_argument("--lock", default="dvc.lock")
    args = parser.parse_args()
    restore_targets(args.target, lock_path=args.lock)


if __name__ == "__main__":
    main()
