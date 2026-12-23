"""Execute ordered SQL modeling layers in DuckDB and generate reconciliation report."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import duckdb

from behind_the_sales.config import get_project_root, load_project_config

PHASE_02_FOLDERS = (
    "02_staging",
    "03_dimensions",
    "04_facts",
)


def execute_sql_folders(
    db_path: Path,
    sql_root: Path,
    folders: tuple[str, ...] = PHASE_02_FOLDERS,
) -> list[str]:
    """Execute all .sql files in the given ordered folders inside DuckDB."""
    executed: list[str] = []
    con = duckdb.connect(str(db_path))
    try:
        for folder in folders:
            folder_path = sql_root / folder
            if not folder_path.is_dir():
                continue
            for sql_file in sorted(folder_path.glob("*.sql")):
                sql_text = sql_file.read_text(encoding="utf-8")
                con.execute(sql_text)
                executed.append(f"{folder}/{sql_file.name}")
    finally:
        con.close()
    return executed


def collect_phase02_reconciliation(db_path: Path) -> dict[str, Any]:
    """Collect row counts, deduplication reconciliation, and category breakdown."""
    con = duckdb.connect(str(db_path), read_only=True)
    try:
        raw_rows = int(
            con.execute("SELECT COUNT(*) FROM raw.online_retail_lines").fetchone()[0]
        )
        stg_summary = con.execute(
            """
            SELECT
                COUNT(*) AS stg_rows,
                SUM(CASE WHEN is_cross_sheet_overlap THEN 1 ELSE 0 END) AS overlap_rows,
                SUM(CASE WHEN NOT is_cross_sheet_overlap AND is_within_sheet_duplicate
                         THEN 1 ELSE 0 END) AS non_overlap_within_dups
            FROM staging.stg_retail_lines
            """
        ).fetchone()
        fact_rows = int(
            con.execute("SELECT COUNT(*) FROM core.fact_sales_lines").fetchone()[0]
        )
        dims = {
            "dim_date": int(con.execute("SELECT COUNT(*) FROM core.dim_date").fetchone()[0]),
            "dim_product": int(
                con.execute("SELECT COUNT(*) FROM core.dim_product").fetchone()[0]
            ),
            "dim_customer": int(
                con.execute("SELECT COUNT(*) FROM core.dim_customer").fetchone()[0]
            ),
            "dim_country": int(
                con.execute("SELECT COUNT(*) FROM core.dim_country").fetchone()[0]
            ),
        }
        categories = con.execute(
            """
            SELECT
                record_category,
                COUNT(*) AS row_count,
                COUNT(DISTINCT invoice_no) AS distinct_invoices,
                CAST(SUM(line_amount) AS DOUBLE) AS sum_line_amount
            FROM core.fact_sales_lines
            GROUP BY record_category
            ORDER BY row_count DESC
            """
        ).fetchall()
    finally:
        con.close()

    return {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "raw_rows": raw_rows,
        "staging_rows": int(stg_summary[0]),
        "cross_sheet_overlap_removed": int(stg_summary[1]),
        "within_sheet_duplicates_removed": int(stg_summary[2]),
        "fact_rows": fact_rows,
        "dimensions": dims,
        "fact_categories": [
            {
                "record_category": r[0],
                "row_count": int(r[1]),
                "distinct_invoices": int(r[2]),
                "sum_line_amount": round(float(r[3]), 2),
            }
            for r in categories
        ],
    }


def render_reconciliation_md(rec: dict[str, Any]) -> str:
    """Render Phase 02 modeling reconciliation report as Markdown."""
    lines = [
        "# Phase 02 — SQL Modeling & Row Reconciliation Report",
        "",
        f"- **Generated at (UTC):** `{rec['generated_at_utc']}`",
        "",
        "## 1. End-to-End Row Reconciliation (`raw` → `staging` → `core.fact_sales_lines`)",
        "",
        "| Stage / Adjustment | Row Count | Notes |",
        "|---|---:|---|",
        f"| `raw.online_retail_lines` | {rec['raw_rows']:,} | "
        "100% verbatim load from both Excel sheets |",
        f"| `staging.stg_retail_lines` | {rec['staging_rows']:,} | "
        "1:1 match with raw (adds flags & categories) |",
        f"| `(-) Cross-sheet overlap (2010-12-01..09)` | "
        f"-{rec['cross_sheet_overlap_removed']:,} | "
        "Removed from `Year 2009-2010` (`Year 2010-2011` authoritative) |",
        f"| `(-) Within-sheet exact duplicates` | "
        f"-{rec['within_sheet_duplicates_removed']:,} | "
        "Exact duplicates on non-overlap rows |",
        f"| **`core.fact_sales_lines`** | **{rec['fact_rows']:,}** | "
        "Deduplicated invoice-line fact table |",
        "",
        "## 2. Dimension Table Counts (`core` Schema)",
        "",
        "| Dimension Table | Primary Key | Row Count |",
        "|---|---|---:|",
        f"| `core.dim_date` | `date_key` | {rec['dimensions']['dim_date']:,} |",
        f"| `core.dim_product` | `stock_code_norm` | {rec['dimensions']['dim_product']:,} |",
        f"| `core.dim_customer` | `customer_id` | {rec['dimensions']['dim_customer']:,} |",
        f"| `core.dim_country` | `country` | {rec['dimensions']['dim_country']:,} |",
        "",
        "## 3. `core.fact_sales_lines` Breakdown by `record_category`",
        "",
        "| `record_category` | Rows | % of Fact | Distinct Invoices | Sum Line Amount (GBP) |",
        "|---|---:|---:|---:|---:|",
    ]
    total = rec["fact_rows"]
    for c in rec["fact_categories"]:
        pct = c["row_count"] / total * 100 if total else 0.0
        lines.append(
            f"| `{c['record_category']}` | {c['row_count']:,} | {pct:.2f}% | "
            f"{c['distinct_invoices']:,} | {c['sum_line_amount']:,.2f} |"
        )
    lines.append("")
    return "\n".join(lines)


def run_phase02_build() -> tuple[list[str], Path, dict[str, Any]]:
    """Build Phase 02 DuckDB models and write reconciliation report."""
    root = get_project_root()
    paths = load_project_config()["paths"]
    db_path = root / paths["database_file"]
    sql_root = root / paths["sql_dir"]

    executed = execute_sql_folders(db_path, sql_root, PHASE_02_FOLDERS)
    rec = collect_phase02_reconciliation(db_path)

    report_path = root / "reports" / "data-quality" / "02-modeling-reconciliation.md"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(render_reconciliation_md(rec), encoding="utf-8")
    return executed, report_path, rec


if __name__ == "__main__":
    scripts, out_md, summary = run_phase02_build()
    print("Executed SQL scripts:", ", ".join(scripts))
    print(f"Reconciliation report: {out_md}")
    print(f"core.fact_sales_lines rows: {summary['fact_rows']:,}")
