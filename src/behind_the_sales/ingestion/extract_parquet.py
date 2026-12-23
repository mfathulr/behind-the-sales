"""Reproducible streaming Excel-to-Parquet extraction for UCI Online Retail II."""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pyarrow as pa
import pyarrow.parquet as pq
from openpyxl import load_workbook

from behind_the_sales.config import get_project_root, load_dataset_config

RAW_PARQUET_SCHEMA = pa.schema(
    [
        ("invoice", pa.string()),
        ("stock_code", pa.string()),
        ("description", pa.string()),
        ("quantity", pa.int64()),
        ("invoice_date", pa.timestamp("us")),
        ("price", pa.float64()),
        ("customer_id", pa.string()),
        ("country", pa.string()),
        ("source_file", pa.string()),
        ("source_sheet", pa.string()),
        ("source_row_number", pa.int64()),
        ("ingested_at_utc", pa.timestamp("us", tz="UTC")),
    ]
)


def _to_clean_str(value: Any) -> str | None:
    """Convert cell value to string preserving identifiers cleanly; None stays None."""
    if value is None:
        return None
    if isinstance(value, bool):
        return str(value)
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        if value.is_integer():
            return str(int(value))
        return str(value)
    return str(value)


def _slugify_sheet(sheet_name: str) -> str:
    """Convert a sheet name like 'Year 2009-2010' into 'online_retail_2009_2010'."""
    years = re.findall(r"\d{4}", sheet_name)
    if len(years) == 2:
        return f"online_retail_{years[0]}_{years[1]}"
    cleaned = re.sub(r"[^a-z0-9]+", "_", sheet_name.lower()).strip("_")
    return f"online_retail_{cleaned}"


def _write_batch(
    writer: pq.ParquetWriter,
    columns: dict[str, list[Any]],
) -> None:
    table = pa.Table.from_pydict(columns, schema=RAW_PARQUET_SCHEMA)
    writer.write_table(table)


def extract_workbook_to_parquet(
    workbook_path: Path,
    output_dir: Path,
    batch_size: int = 50_000,
) -> dict[str, Any]:
    """Stream all sheets of an Excel workbook into typed Parquet files."""
    if not workbook_path.is_file():
        raise FileNotFoundError(f"Source workbook not found: {workbook_path}")

    output_dir.mkdir(parents=True, exist_ok=True)
    ingested_at = datetime.now(timezone.utc)
    wb = load_workbook(filename=workbook_path, read_only=True, data_only=True)
    outputs: list[dict[str, Any]] = []

    try:
        for sheet_name in wb.sheetnames:
            ws = wb[sheet_name]
            rows_iter = ws.iter_rows(values_only=True)
            header = next(rows_iter, None)
            if header is None:
                continue

            header_map = {str(h).strip().lower(): idx for idx, h in enumerate(header)}
            required = {
                "invoice": header_map.get("invoice", header_map.get("invoiceno")),
                "stock_code": header_map.get("stockcode"),
                "description": header_map.get("description"),
                "quantity": header_map.get("quantity"),
                "invoice_date": header_map.get("invoicedate"),
                "price": header_map.get("price", header_map.get("unitprice")),
                "customer_id": header_map.get("customer id", header_map.get("customerid")),
                "country": header_map.get("country"),
            }
            missing = [k for k, v in required.items() if v is None]
            if missing:
                raise ValueError(f"Missing required columns in sheet '{sheet_name}': {missing}")

            out_file = output_dir / f"{_slugify_sheet(sheet_name)}.parquet"
            writer = pq.ParquetWriter(out_file, RAW_PARQUET_SCHEMA, compression="snappy")

            buf: dict[str, list[Any]] = {name: [] for name in RAW_PARQUET_SCHEMA.names}
            row_count = 0

            try:
                for row_idx, row in enumerate(rows_iter, start=1):
                    row_count += 1
                    buf["invoice"].append(_to_clean_str(row[required["invoice"]]))
                    buf["stock_code"].append(_to_clean_str(row[required["stock_code"]]))
                    buf["description"].append(_to_clean_str(row[required["description"]]))
                    qty = row[required["quantity"]]
                    buf["quantity"].append(int(qty) if qty is not None else None)
                    buf["invoice_date"].append(row[required["invoice_date"]])
                    prc = row[required["price"]]
                    buf["price"].append(float(prc) if prc is not None else None)
                    buf["customer_id"].append(_to_clean_str(row[required["customer_id"]]))
                    buf["country"].append(_to_clean_str(row[required["country"]]))
                    buf["source_file"].append(workbook_path.name)
                    buf["source_sheet"].append(sheet_name)
                    buf["source_row_number"].append(row_idx)
                    buf["ingested_at_utc"].append(ingested_at)

                    if len(buf["invoice"]) >= batch_size:
                        _write_batch(writer, buf)
                        buf = {name: [] for name in RAW_PARQUET_SCHEMA.names}

                if buf["invoice"]:
                    _write_batch(writer, buf)
            finally:
                writer.close()

            pf = pq.ParquetFile(out_file)
            outputs.append(
                {
                    "sheet_name": sheet_name,
                    "parquet_file": out_file.name,
                    "row_count": row_count,
                    "parquet_num_rows": pf.metadata.num_rows,
                    "size_bytes": out_file.stat().st_size,
                }
            )
    finally:
        wb.close()

    return {
        "extracted_at_utc": ingested_at.isoformat(timespec="seconds"),
        "source_file": workbook_path.name,
        "total_rows_extracted": sum(o["row_count"] for o in outputs),
        "outputs": outputs,
    }


def run_extraction() -> tuple[Path, dict[str, Any]]:
    """Run Excel-to-Parquet extraction using config/dataset.yaml and record summary."""
    root = get_project_root()
    dataset_cfg = load_dataset_config()["dataset"]
    raw_path = root / dataset_cfg["raw_file"]
    staging_dir = root / dataset_cfg["staging_dir"]
    metadata_dir = root / dataset_cfg["metadata_dir"]
    metadata_dir.mkdir(parents=True, exist_ok=True)

    summary = extract_workbook_to_parquet(raw_path, staging_dir)
    summary_path = metadata_dir / "extraction_summary.json"
    summary_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary_path, summary


if __name__ == "__main__":
    out_summary, res = run_extraction()
    print(f"Extraction summary written to: {out_summary}")
    print(f"Total rows extracted: {res['total_rows_extracted']:,}")
    for item in res["outputs"]:
        print(
            f"  - {item['sheet_name']} -> {item['parquet_file']} "
            f"({item['parquet_num_rows']:,} rows, {item['size_bytes']:,} bytes)"
        )
