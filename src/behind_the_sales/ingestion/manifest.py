"""Source metadata and SHA-256 checksum manifest generation and verification."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from behind_the_sales.config import get_project_root, load_dataset_config


def compute_sha256(file_path: Path, chunk_size: int = 1024 * 1024) -> str:
    """Compute lowercase hexadecimal SHA-256 digest of a file in streaming chunks."""
    if not file_path.is_file():
        raise FileNotFoundError(f"File not found for hashing: {file_path}")

    hasher = hashlib.sha256()
    with file_path.open("rb") as handle:
        while chunk := handle.read(chunk_size):
            hasher.update(chunk)
    return hasher.hexdigest()


def build_source_manifest(
    raw_path: Path,
    dataset_cfg: dict[str, Any],
    audit_data: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build a structured source metadata and checksum manifest."""
    stat = raw_path.stat()
    sha256_hex = compute_sha256(raw_path)

    manifest: dict[str, Any] = {
        "manifest_version": "1.0",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "dataset": {
            "name": dataset_cfg["name"],
            "source_url": dataset_cfg["source_url"],
            "doi": dataset_cfg["doi"],
            "license": dataset_cfg["license"],
        },
        "source_file": {
            "name": raw_path.name,
            "relative_path": dataset_cfg["raw_file"],
            "format": raw_path.suffix.lstrip(".").lower(),
            "size_bytes": stat.st_size,
            "size_mb": round(stat.st_size / (1024 * 1024), 2),
            "modified_at_utc": datetime.fromtimestamp(
                stat.st_mtime, tz=timezone.utc
            ).isoformat(timespec="seconds"),
            "sha256": sha256_hex,
        },
    }

    if audit_data is not None:
        wb = audit_data.get("workbook", {})
        sheets = audit_data.get("sheets", [])
        manifest["verified_structure"] = {
            "audited_at_utc": audit_data.get("audited_at_utc"),
            "sheet_count": wb.get("sheet_count"),
            "sheet_names": wb.get("sheet_names"),
            "total_row_count": wb.get("total_row_count"),
            "headers_identical_across_sheets": wb.get("headers_identical_across_sheets"),
            "cross_sheet_date_overlap": wb.get("cross_sheet_date_overlap"),
            "sheets": [
                {
                    "sheet_name": s["sheet_name"],
                    "row_count": s["row_count"],
                    "headers": s["headers"],
                    "min_invoice_date": s["min_invoice_date"],
                    "max_invoice_date": s["max_invoice_date"],
                }
                for s in sheets
            ],
        }

    return manifest


def verify_source_checksum(manifest_path: Path, project_root: Path | None = None) -> bool:
    """Verify that the local raw file matches the manifest size and SHA-256 digest."""
    root = project_root or get_project_root()
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    source_meta = manifest["source_file"]
    raw_path = root / source_meta["relative_path"]

    if not raw_path.is_file():
        return False
    if raw_path.stat().st_size != source_meta["size_bytes"]:
        return False
    return compute_sha256(raw_path) == source_meta["sha256"]


def run_manifest_generation() -> tuple[Path, Path, dict[str, Any]]:
    """Generate source_manifest.json and source_checksums.sha256 in data/metadata/."""
    root = get_project_root()
    dataset_cfg = load_dataset_config()["dataset"]
    raw_path = root / dataset_cfg["raw_file"]
    metadata_dir = root / dataset_cfg["metadata_dir"]
    metadata_dir.mkdir(parents=True, exist_ok=True)

    audit_path = metadata_dir / "source_audit.json"
    audit_data = (
        json.loads(audit_path.read_text(encoding="utf-8")) if audit_path.is_file() else None
    )

    manifest = build_source_manifest(raw_path, dataset_cfg, audit_data=audit_data)

    manifest_path = metadata_dir / "source_manifest.json"
    checksum_path = metadata_dir / "source_checksums.sha256"

    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    checksum_line = (
        f"{manifest['source_file']['sha256']}  {manifest['source_file']['relative_path']}\n"
    )
    checksum_path.write_text(checksum_line, encoding="utf-8")
    return manifest_path, checksum_path, manifest


if __name__ == "__main__":
    m_path, c_path, result = run_manifest_generation()
    print(f"Manifest written to: {m_path}")
    print(f"Checksum written to: {c_path}")
    print(f"SHA-256: {result['source_file']['sha256']}")
