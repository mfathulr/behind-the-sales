"""Unit tests for source metadata manifest and SHA-256 checksum verification."""

import hashlib
import json
from pathlib import Path

from behind_the_sales.ingestion.manifest import (
    build_source_manifest,
    compute_sha256,
    verify_source_checksum,
)


def test_compute_sha256_matches_hashlib(tmp_path: Path) -> None:
    sample = tmp_path / "sample.bin"
    payload = b"behind-the-sales-immutable-test-payload"
    sample.write_bytes(payload)

    expected = hashlib.sha256(payload).hexdigest()
    assert compute_sha256(sample, chunk_size=8) == expected


def test_build_and_verify_manifest(tmp_path: Path) -> None:
    raw_dir = tmp_path / "data" / "raw"
    raw_dir.mkdir(parents=True)
    raw_file = raw_dir / "test_retail.xlsx"
    raw_file.write_bytes(b"original-source-bytes")

    dataset_cfg = {
        "name": "UCI Online Retail II",
        "source_url": "https://archive.ics.uci.edu/dataset/502/online+retail+ii",
        "doi": "10.24432/C5CG6D",
        "license": "CC BY 4.0",
        "raw_file": "data/raw/test_retail.xlsx",
    }

    manifest = build_source_manifest(raw_file, dataset_cfg)
    manifest_path = tmp_path / "source_manifest.json"
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

    assert verify_source_checksum(manifest_path, project_root=tmp_path) is True

    # Modifying the file must cause verification to fail
    raw_file.write_bytes(b"tampered-source-bytes")
    assert verify_source_checksum(manifest_path, project_root=tmp_path) is False
