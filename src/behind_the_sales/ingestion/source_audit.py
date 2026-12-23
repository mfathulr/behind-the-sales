"""Read-only local source-file audit for UCI Online Retail II workbook."""

from __future__ import annotations

import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from openpyxl import load_workbook

from behind_the_sales.config import get_project_root, load_dataset_config


def _serialize_cell(value: Any) -> Any:
    """Convert cell values to JSON-safe representations."""
    if isinstance(value, datetime):
        return value.isoformat(sep=" ")
    return value


def audit_excel_workbook(
    workbook_path: Path,
    relative_path: str | None = None,
) -> dict[str, Any]:
    """Audit an Excel workbook in read-only streaming mode without modifying it."""
    if not workbook_path.is_file():
        raise FileNotFoundError(f"Source workbook not found: {workbook_path}")

    stat = workbook_path.stat()
    wb = load_workbook(filename=workbook_path, read_only=True, data_only=True)

    try:
        sheet_names = list(wb.sheetnames)
        sheets_report: list[dict[str, Any]] = []

        for sheet_name in sheet_names:
            ws = wb[sheet_name]
            rows_iter = ws.iter_rows(values_only=True)

            try:
                raw_header = next(rows_iter)
            except StopIteration:
                sheets_report.append(
                    {
                        "sheet_name": sheet_name,
                        "column_count": 0,
                        "headers": [],
                        "row_count": 0,
                        "null_counts": {},
                        "non_null_counts": {},
                        "observed_types": {},
                        "min_invoice_date": None,
                        "max_invoice_date": None,
                        "sample_rows": [],
                    }
                )
                continue

            headers = [str(col) if col is not None else "" for col in raw_header]
            col_count = len(headers)
            date_col_idx = next(
                (i for i, h in enumerate(headers) if h.strip().lower() == "invoicedate"),
                None,
            )

            row_count = 0
            null_counts = [0] * col_count
            type_counters = [Counter() for _ in range(col_count)]
            min_dt: datetime | None = None
            max_dt: datetime | None = None
            sample_rows: list[dict[str, Any]] = []

            for row in rows_iter:
                row_count += 1
                padded = tuple(row) + (None,) * max(0, col_count - len(row))

                for idx in range(col_count):
                    val = padded[idx]
                    if val is None or (isinstance(val, str) and val.strip() == ""):
                        null_counts[idx] += 1
                    type_counters[idx][type(val).__name__] += 1

                if date_col_idx is not None:
                    dt_val = padded[date_col_idx]
                    if isinstance(dt_val, datetime):
                        if min_dt is None or dt_val < min_dt:
                            min_dt = dt_val
                        if max_dt is None or dt_val > max_dt:
                            max_dt = dt_val

                if len(sample_rows) < 3:
                    sample_rows.append(
                        {headers[i]: _serialize_cell(padded[i]) for i in range(col_count)}
                    )

            sheets_report.append(
                {
                    "sheet_name": sheet_name,
                    "column_count": col_count,
                    "headers": headers,
                    "row_count": row_count,
                    "null_counts": {headers[i]: null_counts[i] for i in range(col_count)},
                    "non_null_counts": {
                        headers[i]: row_count - null_counts[i] for i in range(col_count)
                    },
                    "observed_types": {
                        headers[i]: dict(sorted(type_counters[i].items()))
                        for i in range(col_count)
                    },
                    "min_invoice_date": min_dt.isoformat(sep=" ") if min_dt else None,
                    "max_invoice_date": max_dt.isoformat(sep=" ") if max_dt else None,
                    "sample_rows": sample_rows,
                }
            )
    finally:
        wb.close()

    header_sets = [tuple(s["headers"]) for s in sheets_report]
    headers_identical = len(set(header_sets)) <= 1

    date_overlap: dict[str, Any] = {
        "checked": False,
        "overlap_detected": False,
        "overlap_start": None,
        "overlap_end": None,
    }
    if len(sheets_report) >= 2:
        s0_max = sheets_report[0]["max_invoice_date"]
        s1_min = sheets_report[1]["min_invoice_date"]
        if s0_max and s1_min:
            date_overlap["checked"] = True
            if s0_max >= s1_min:
                date_overlap["overlap_detected"] = True
                date_overlap["overlap_start"] = s1_min
                date_overlap["overlap_end"] = s0_max

    return {
        "audited_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "file": {
            "name": workbook_path.name,
            "relative_path": relative_path or workbook_path.name,
            "size_bytes": stat.st_size,
            "size_mb": round(stat.st_size / (1024 * 1024), 2),
            "modified_at_utc": datetime.fromtimestamp(
                stat.st_mtime, tz=timezone.utc
            ).isoformat(timespec="seconds"),
            "format": workbook_path.suffix.lstrip(".").lower(),
        },
        "workbook": {
            "sheet_count": len(sheet_names),
            "sheet_names": sheet_names,
            "total_row_count": sum(s["row_count"] for s in sheets_report),
            "headers_identical_across_sheets": headers_identical,
            "cross_sheet_date_overlap": date_overlap,
        },
        "sheets": sheets_report,
    }


def render_audit_markdown(audit: dict[str, Any]) -> str:
    """Render a concise Markdown audit report from the structured audit dictionary."""
    f = audit["file"]
    wb = audit["workbook"]
    overlap = wb["cross_sheet_date_overlap"]

    lines = [
        "# Task 01A — Local Source-File Audit Report",
        "",
        f"- **Audited at (UTC):** `{audit['audited_at_utc']}`",
        f"- **Source file:** `{f['relative_path']}`",
        f"- **Format:** `{f['format']}`",
        f"- **Size:** `{f['size_bytes']:,}` bytes (`{f['size_mb']}` MB)",
        f"- **Sheets (`{wb['sheet_count']}`):** {', '.join(f'`{s}`' for s in wb['sheet_names'])}",
        f"- **Total data rows (all sheets combined):** `{wb['total_row_count']:,}`",
        f"- **Identical headers across sheets:** `{wb['headers_identical_across_sheets']}`",
        f"- **Cross-sheet date overlap detected:** `{overlap['overlap_detected']}`"
        + (
            f" (`{overlap['overlap_start']}` to `{overlap['overlap_end']}`)"
            if overlap["overlap_detected"]
            else ""
        ),
        "",
        "## Sheet Summary",
        "",
        "| Sheet | Columns | Data Rows | Min InvoiceDate | Max InvoiceDate |",
        "|---|---:|---:|---|---|",
    ]

    for s in audit["sheets"]:
        lines.append(
            f"| `{s['sheet_name']}` | {s['column_count']} | {s['row_count']:,} | "
            f"`{s['min_invoice_date']}` | `{s['max_invoice_date']}` |"
        )

    for s in audit["sheets"]:
        lines.extend(
            [
                "",
                f"## Schema & Nullability — `{s['sheet_name']}`",
                "",
                (
                    "| Column Header | Non-Null Rows | Null / Blank Rows "
                    "| Null % | Observed Python Types |"
                ),
                "|---|---:|---:|---:|---|",
            ]
        )
        total = s["row_count"]
        for header in s["headers"]:
            nulls = s["null_counts"][header]
            non_nulls = s["non_null_counts"][header]
            null_pct = (nulls / total * 100) if total else 0.0
            types_str = ", ".join(
                f"`{k}`: {v:,}" for k, v in s["observed_types"][header].items()
            )
            lines.append(
                f"| `{header}` | {non_nulls:,} | {nulls:,} | {null_pct:.2f}% | {types_str} |"
            )

    lines.append("")
    return "\n".join(lines)


def run_source_audit() -> tuple[Path, Path, dict[str, Any]]:
    """Run the read-only source audit configured in config/dataset.yaml and save outputs."""
    root = get_project_root()
    dataset_cfg = load_dataset_config()["dataset"]
    raw_rel = dataset_cfg["raw_file"]
    raw_path = root / raw_rel

    audit = audit_excel_workbook(raw_path, relative_path=raw_rel)

    json_path = root / dataset_cfg["metadata_dir"] / "source_audit.json"
    md_path = root / "reports" / "profiling" / "01a-source-file-audit.md"
    json_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.parent.mkdir(parents=True, exist_ok=True)

    json_path.write_text(json.dumps(audit, indent=2), encoding="utf-8")
    md_path.write_text(render_audit_markdown(audit), encoding="utf-8")
    return json_path, md_path, audit


if __name__ == "__main__":
    json_out, md_out, result = run_source_audit()
    print(f"Audit JSON written to: {json_out}")
    print(f"Audit Markdown written to: {md_out}")
    print(f"Total rows audited: {result['workbook']['total_row_count']:,}")
