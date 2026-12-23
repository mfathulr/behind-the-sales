"""Integration tests for Phase 01 pipeline reproducibility."""

from datetime import datetime
from pathlib import Path

import duckdb
from openpyxl import Workbook

from behind_the_sales.config import get_project_root
from behind_the_sales.ingestion.extract_parquet import extract_workbook_to_parquet
from behind_the_sales.ingestion.load_duckdb_raw import load_raw_to_duckdb
from behind_the_sales.ingestion.manifest import verify_source_checksum


def test_real_source_manifest_checksum_matches_immutable_raw_file() -> None:
    root = get_project_root()
    manifest_path = root / "data" / "metadata" / "source_manifest.json"
    assert manifest_path.is_file()
    assert verify_source_checksum(manifest_path, project_root=root) is True


def test_extract_and_duckdb_raw_load_is_idempotent(tmp_path: Path) -> None:
    wb_path = tmp_path / "mini_retail.xlsx"
    wb = Workbook()
    ws = wb.active
    ws.title = "Year 2009-2010"
    ws.append(
        [
            "Invoice",
            "StockCode",
            "Description",
            "Quantity",
            "InvoiceDate",
            "Price",
            "Customer ID",
            "Country",
        ]
    )
    ws.append(
        [
            "489434",
            "85048",
            "ITEM A",
            10,
            datetime(2009, 12, 1, 7, 45),
            2.5,
            13085,
            "United Kingdom",
        ]
    )
    ws.append(
        [
            "C489435",
            "85048",
            "ITEM A",
            -2,
            datetime(2009, 12, 1, 8, 0),
            2.5,
            13085,
            "United Kingdom",
        ]
    )
    wb.save(wb_path)

    staging_dir = tmp_path / "staging"
    db_path = tmp_path / "test.duckdb"
    sql_root = get_project_root() / "sql"

    extract_workbook_to_parquet(wb_path, staging_dir)
    first_run = load_raw_to_duckdb(db_path, staging_dir, sql_root)
    second_run = load_raw_to_duckdb(db_path, staging_dir, sql_root)

    assert first_run["total_rows_loaded"] == 2
    assert second_run["total_rows_loaded"] == 2

    con = duckdb.connect(str(db_path), read_only=True)
    try:
        schemas = {
            r[0]
            for r in con.execute(
                "SELECT schema_name FROM information_schema.schemata"
            ).fetchall()
        }
        assert {"raw", "staging", "core", "marts", "metrics"}.issubset(schemas)
    finally:
        con.close()
