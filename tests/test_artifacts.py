"""Tests for selective DVC artifact restoration in cloud containers."""

import hashlib
import io
import json
from pathlib import Path

import yaml

from machinepulse.artifacts import object_key, restore_targets


class FakeS3Client:
    def __init__(self, objects: dict[str, bytes]) -> None:
        self.objects = objects

    def get_object(self, *, Bucket: str, Key: str) -> dict[str, io.BytesIO]:
        assert Bucket == "dvc"
        return {"Body": io.BytesIO(self.objects[Key])}


def _md5(content: bytes) -> str:
    return hashlib.md5(content, usedforsecurity=False).hexdigest()


def test_object_key_uses_dvc_cache_layout() -> None:
    assert object_key("abcdef") == "files/md5/ab/cdef"


def test_restore_targets_downloads_verified_directory(tmp_path: Path, monkeypatch) -> None:
    content = b"model bytes"
    file_hash = _md5(content)
    manifest = json.dumps([{"md5": file_hash, "relpath": "model.pt"}]).encode()
    directory_hash = f"{_md5(manifest)}.dir"
    target = tmp_path / "model"
    lock = {
        "stages": {
            "model": {
                "outs": [{"path": str(target), "md5": directory_hash}],
            }
        }
    }
    lock_path = tmp_path / "dvc.lock"
    lock_path.write_text(yaml.safe_dump(lock), encoding="utf-8")
    client = FakeS3Client(
        {
            object_key(directory_hash): manifest,
            object_key(file_hash): content,
        }
    )
    monkeypatch.setenv("DVC_S3_BUCKET", "dvc")

    restored = restore_targets([str(target)], lock_path=lock_path, client=client)

    assert restored[str(target)] == 1
    assert (target / "model.pt").read_bytes() == content
