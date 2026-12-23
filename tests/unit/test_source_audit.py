"""Unit tests for the read-only Excel source-file audit module."""

from datetime import datetime
from pathlib import Path

from openpyxl import Workbook

from behind_the_sales.ingestion.source_audit import (
    audit_excel_workbook,
    render_audit_markdown,
)


def _create_sample_workbook(path: Path) -> Path:
    wb = Workbook()
    ws1 = wb.active
    ws1.title = "Year 2009-2010"
    ws1.append(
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
    ws1.append(
        [
            "489434",
            "85048",
            "SAMPLE ITEM",
            12,
            datetime(2009, 12, 1, 7, 45),
            6.95,
            13085.0,
            "United Kingdom",
        ]
    )
    ws1.append(
        [
            "536365",
            "85123A",
            None,
            6,
            datetime(2010, 12, 5, 10, 0),
            2.55,
            None,
            "United Kingdom",
        ]
    )

    ws2 = wb.create_sheet(title="Year 2010-2011")
    ws2.append(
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
    ws2.append(
        [
            "536365",
            "85123A",
            "HEART HOLDER",
            6,
            datetime(2010, 12, 1, 8, 26),
            2.55,
            17850.0,
            "United Kingdom",
        ]
    )
    wb.save(path)
    return path


def test_audit_excel_workbook_detects_schema_counts_and_overlap(tmp_path: Path) -> None:
    wb_path = _create_sample_workbook(tmp_path / "sample_retail.xlsx")
    audit = audit_excel_workbook(wb_path, relative_path="data/raw/sample_retail.xlsx")

    assert audit["file"]["name"] == "sample_retail.xlsx"
    assert audit["workbook"]["sheet_count"] == 2
    assert audit["workbook"]["sheet_names"] == ["Year 2009-2010", "Year 2010-2011"]
    assert audit["workbook"]["total_row_count"] == 3
    assert audit["workbook"]["headers_identical_across_sheets"] is True

    overlap = audit["workbook"]["cross_sheet_date_overlap"]
    assert overlap["checked"] is True
    assert overlap["overlap_detected"] is True
    assert overlap["overlap_start"] == "2010-12-01 08:26:00"
    assert overlap["overlap_end"] == "2010-12-05 10:00:00"

    sheet0 = audit["sheets"][0]
    assert sheet0["row_count"] == 2
    assert sheet0["null_counts"]["Description"] == 1
    assert sheet0["null_counts"]["Customer ID"] == 1
    assert sheet0["null_counts"]["Invoice"] == 0

    markdown = render_audit_markdown(audit)
    assert "Task 01A — Local Source-File Audit Report" in markdown
    assert "`Year 2009-2010`" in markdown
    assert "`Customer ID`" in markdown
