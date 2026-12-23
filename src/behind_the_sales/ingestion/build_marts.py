"""Build Phase 03 analytical marts & KPI views, export Tableau extracts, and reconcile."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import duckdb

from behind_the_sales.config import get_project_root, load_project_config
from behind_the_sales.ingestion.build_warehouse import execute_sql_folders

PHASE_03_FOLDERS = (
    "05_marts",
    "06_metrics",
)

EXPORT_TABLES = (
    ("marts", "mart_sales_monthly"),
    ("marts", "mart_product_performance"),
    ("marts", "mart_customer_summary"),
    ("marts", "mart_cohort_retention"),
    ("marts", "mart_product_basket"),
    ("marts", "mart_geography"),
    ("marts", "mart_cancellations_invoices"),
    ("metrics", "kpi_executive_summary"),
    ("metrics", "kpi_reconciliation_bridge"),
)


def export_tableau_marts(db_path: Path, export_dir: Path) -> list[dict[str, Any]]:
    """Export governed marts & KPI views to CSV and Parquet per ADR-004."""
    export_dir.mkdir(parents=True, exist_ok=True)
    exported: list[dict[str, Any]] = []

    con = duckdb.connect(str(db_path), read_only=True)
    try:
        for schema, name in EXPORT_TABLES:
            fq = f"{schema}.{name}"
            row_count = int(con.execute(f"SELECT COUNT(*) FROM {fq}").fetchone()[0])
            csv_path = export_dir / f"{name}.csv"
            pq_path = export_dir / f"{name}.parquet"

            con.execute(
                f"COPY (SELECT * FROM {fq}) TO '{csv_path.as_posix()}' (HEADER, DELIMITER ',')"
            )
            con.execute(
                f"COPY (SELECT * FROM {fq}) TO '{pq_path.as_posix()}' (FORMAT PARQUET)"
            )
            exported.append(
                {
                    "table": fq,
                    "row_count": row_count,
                    "csv_file": csv_path.name,
                    "parquet_file": pq_path.name,
                }
            )
    finally:
        con.close()

    return exported


def collect_phase03_summary(db_path: Path) -> dict[str, Any]:
    """Collect executive KPI summary and cross-mart reconciliation bridge."""
    con = duckdb.connect(str(db_path), read_only=True)
    try:
        kpi_cols = [
            d[0] for d in con.execute("DESCRIBE metrics.kpi_executive_summary").fetchall()
        ]
        kpi_row = con.execute("SELECT * FROM metrics.kpi_executive_summary").fetchone()
        kpis = {
            col: (float(val) if hasattr(val, "__float__") and not isinstance(val, int) else val)
            for col, val in zip(kpi_cols, kpi_row)
        }
        bridge_rows = con.execute(
            "SELECT source_layer, gross_sales, cancellation_value, net_sales_proxy "
            "FROM metrics.kpi_reconciliation_bridge"
        ).fetchall()
    finally:
        con.close()

    return {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "kpis": kpis,
        "bridge": [
            {
                "source_layer": r[0],
                "gross_sales": float(r[1]),
                "cancellation_value": float(r[2]),
                "net_sales_proxy": float(r[3]),
            }
            for r in bridge_rows
        ],
    }


def render_phase03_reconciliation_md(
    summary: dict[str, Any],
    exported: list[dict[str, Any]],
) -> str:
    """Render Phase 03 reconciliation and Tableau export evidence report."""
    k = summary["kpis"]
    lines = [
        "# Phase 03 — Analytical Marts & KPI Reconciliation Report",
        "",
        f"- **Generated at (UTC):** `{summary['generated_at_utc']}`",
        "",
        "## 1. Governed Executive KPI Scorecard (`metrics.kpi_executive_summary`)",
        "",
        "| KPI | Value |",
        "|---|---:|",
        f"| Gross Sales (`KPI-001`) | £{k['gross_sales']:,.2f} |",
        f"| Cancellation Value (`KPI-002`) | £{k['cancellation_value']:,.2f} |",
        f"| Net Sales Proxy (`KPI-003`) | £{k['net_sales_proxy']:,.2f} |",
        f"| Cancellation Rate (`KPI-004`) | {k['cancellation_rate'] * 100:.2f}% |",
        f"| Orders (`KPI-005`) | {k['orders']:,} |",
        f"| Cancellation Invoices | {k['cancellation_invoices']:,} |",
        f"| Units Sold (`KPI-006`) | {k['units_sold']:,} |",
        f"| Average Order Value / AOV (`KPI-007`) | £{k['aov']:,.2f} |",
        f"| Average Selling Price / ASP (`KPI-008`) | £{k['asp']:,.4f} |",
        f"| Active Identified Customers (`KPI-009`) | {k['active_customers']:,} |",
        f"| Repeat Customers (≥ 2 Orders) | {k['repeat_customers']:,} |",
        f"| Repeat Customer Rate (`KPI-010`) | {k['repeat_customer_rate'] * 100:.2f}% |",
        f"| Unidentified Customer Gross Sales | £{k['unidentified_gross_sales']:,.2f} |",
        f"| Unidentified Sales Share | {k['unidentified_sales_share'] * 100:.2f}% |",
        "",
        "## 2. Cross-Mart GBP Reconciliation Bridge (`metrics.kpi_reconciliation_bridge`)",
        "",
        "| Source Layer | Gross Sales (GBP) | Cancellation Value (GBP) | Net Sales Proxy (GBP) |",
        "|---|---:|---:|---:|",
    ]
    for b in summary["bridge"]:
        lines.append(
            f"| `{b['source_layer']}` | {b['gross_sales']:,.2f} | "
            f"{b['cancellation_value']:,.2f} | {b['net_sales_proxy']:,.2f} |"
        )

    lines.extend(
        [
            "",
            "## 3. Tableau Governed Mart Exports (`data/processed/tableau_exports/`, ADR-004)",
            "",
            "| Table / View | Rows | CSV Export | Parquet Export |",
            "|---|---:|---|---|",
        ]
    )
    for item in exported:
        lines.append(
            f"| `{item['table']}` | {item['row_count']:,} | "
            f"`{item['csv_file']}` | `{item['parquet_file']}` |"
        )
    lines.append("")
    return "\n".join(lines)


def run_phase03_build() -> tuple[list[str], list[dict[str, Any]], Path, dict[str, Any]]:
    """Execute Phase 03 SQL marts & metrics, export Tableau files, and write report."""
    root = get_project_root()
    paths = load_project_config()["paths"]
    db_path = root / paths["database_file"]
    sql_root = root / paths["sql_dir"]
    export_dir = root / paths["data_processed"] / "tableau_exports"

    executed = execute_sql_folders(db_path, sql_root, PHASE_03_FOLDERS)
    exported = export_tableau_marts(db_path, export_dir)
    summary = collect_phase03_summary(db_path)

    report_path = root / "reports" / "data-quality" / "03-marts-reconciliation.md"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(render_phase03_reconciliation_md(summary, exported), encoding="utf-8")
    return executed, exported, report_path, summary


if __name__ == "__main__":
    scripts, exports, out_md, res = run_phase03_build()
    print("Executed SQL scripts:", ", ".join(scripts))
    print(f"Exported {len(exports)} Tableau mart files to data/processed/tableau_exports/")
    print(f"Reconciliation report: {out_md}")
    print(f"Gross Sales: £{res['kpis']['gross_sales']:,.2f}")
    print(f"Net Sales Proxy: £{res['kpis']['net_sales_proxy']:,.2f}")
