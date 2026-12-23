"""Unit tests for Excel-to-Parquet extraction."""

from datetime import datetime
from pathlib import Path

import pyarrow.parquet as pq
from openpyxl import Workbook

from behind_the_sales.ingestion.extract_parquet import extract_workbook_to_parquet


def test_extract_workbook_to_parquet_preserves_strings_and_lineage(tmp_path: Path) -> None:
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
            489434,
            85048,
            12345,  # integer description edge case
            12,
            datetime(2009, 12, 1, 7, 45),
            6.95,
            13085.0,
            "United Kingdom",
        ]
    )
    ws.append(
        [
            "C489449",
            "00123A",
            None,
            -2,
            datetime(2009, 12, 1, 10, 33),
            4.25,
            None,
            "France",
        ]
    )
    wb.save(wb_path)

    out_dir = tmp_path / "staging"
    summary = extract_workbook_to_parquet(wb_path, out_dir, batch_size=1)

    assert summary["total_rows_extracted"] == 2
    out_file = out_dir / "online_retail_2009_2010.parquet"
    assert out_file.is_file()

    table = pq.read_table(out_file)
    assert table.num_rows == 2
    assert table.column("invoice").to_pylist() == ["489434", "C489449"]
    assert table.column("stock_code").to_pylist() == ["85048", "00123A"]
    assert table.column("description").to_pylist() == ["12345", None]
    assert table.column("customer_id").to_pylist() == ["13085", None]
    assert table.column("source_row_number").to_pylist() == [1, 2]
    assert table.column("source_sheet").to_pylist() == ["Year 2009-2010", "Year 2009-2010"]
