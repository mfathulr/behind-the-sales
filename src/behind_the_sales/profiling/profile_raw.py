"""DuckDB SQL-based schema profiling (01E) and data quality profiling (01F)."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import duckdb

from behind_the_sales.config import get_project_root, load_project_config


def profile_raw_table(db_path: Path) -> dict[str, Any]:
    """Run comprehensive schema and data-quality profiling on raw.online_retail_lines."""
    con = duckdb.connect(str(db_path), read_only=True)
    try:
        total_rows = int(
            con.execute("SELECT COUNT(*) FROM raw.online_retail_lines").fetchone()[0]
        )

        # 1. Schema & column summary (01E)
        desc_rows = con.execute("DESCRIBE raw.online_retail_lines").fetchall()
        columns_profile: list[dict[str, Any]] = []
        for col_name, col_type, *_ in desc_rows:
            stats = con.execute(
                f"""
                SELECT
                    COUNT(*) AS total_rows,
                    COUNT(*) - COUNT("{col_name}") AS null_count,
                    COUNT(DISTINCT "{col_name}") AS distinct_count,
                    CAST(MIN("{col_name}") AS VARCHAR) AS min_val,
                    CAST(MAX("{col_name}") AS VARCHAR) AS max_val
                FROM raw.online_retail_lines
                """
            ).fetchone()
            columns_profile.append(
                {
                    "column_name": col_name,
                    "duckdb_type": col_type,
                    "total_rows": int(stats[0]),
                    "null_count": int(stats[1]),
                    "null_pct": round(stats[1] / stats[0] * 100, 2) if stats[0] else 0.0,
                    "distinct_count": int(stats[2]),
                    "min_value": stats[3],
                    "max_value": stats[4],
                }
            )

        # 2. Numeric quantiles (01E)
        quantiles: dict[str, dict[str, float]] = {}
        for metric_name, expr in [
            ("quantity", "CAST(quantity AS DOUBLE)"),
            ("price", "price"),
            ("line_amount", "CAST(quantity AS DOUBLE) * price"),
        ]:
            q = con.execute(
                f"""
                SELECT
                    MIN({expr}),
                    QUANTILE_CONT({expr}, 0.01),
                    QUANTILE_CONT({expr}, 0.25),
                    QUANTILE_CONT({expr}, 0.50),
                    QUANTILE_CONT({expr}, 0.75),
                    QUANTILE_CONT({expr}, 0.99),
                    MAX({expr})
                FROM raw.online_retail_lines
                """
            ).fetchone()
            quantiles[metric_name] = {
                "min": round(float(q[0]), 4),
                "p01": round(float(q[1]), 4),
                "p25": round(float(q[2]), 4),
                "median": round(float(q[3]), 4),
                "p75": round(float(q[4]), 4),
                "p99": round(float(q[5]), 4),
                "max": round(float(q[6]), 4),
            }

        # 3. Cross-sheet overlap analysis (01F)
        overlap_stats = con.execute(
            """
            WITH s1 AS (
                SELECT invoice, stock_code, description, quantity, invoice_date,
                       price, customer_id, country
                FROM raw.online_retail_lines
                WHERE source_sheet = 'Year 2009-2010'
                  AND invoice_date >= TIMESTAMP '2010-12-01 00:00:00'
                  AND invoice_date <= TIMESTAMP '2010-12-09 23:59:59'
            ),
            s2 AS (
                SELECT invoice, stock_code, description, quantity, invoice_date,
                       price, customer_id, country
                FROM raw.online_retail_lines
                WHERE source_sheet = 'Year 2010-2011'
                  AND invoice_date >= TIMESTAMP '2010-12-01 00:00:00'
                  AND invoice_date <= TIMESTAMP '2010-12-09 23:59:59'
            ),
            s1_distinct AS (SELECT DISTINCT * FROM s1),
            s2_distinct AS (SELECT DISTINCT * FROM s2),
            inter AS (SELECT * FROM s1_distinct INTERSECT SELECT * FROM s2_distinct)
            SELECT
                (SELECT COUNT(*) FROM s1) AS s1_overlap_rows,
                (SELECT COUNT(*) FROM s2) AS s2_overlap_rows,
                (SELECT COUNT(*) FROM s1_distinct) AS s1_distinct_rows,
                (SELECT COUNT(*) FROM s2_distinct) AS s2_distinct_rows,
                (SELECT COUNT(*) FROM inter) AS shared_distinct_rows
            """
        ).fetchone()

        # 4. Exact duplicate counts (within sheet and combined) (01F)
        dup_stats = con.execute(
            """
            WITH per_sheet AS (
                SELECT
                    source_sheet,
                    COUNT(*) AS total_rows,
                    COUNT(*) - COUNT(DISTINCT (
                        invoice, stock_code, description, quantity,
                        invoice_date, price, customer_id, country
                    )) AS exact_duplicate_excess
                FROM raw.online_retail_lines
                GROUP BY source_sheet
            ),
            combined AS (
                SELECT
                    COUNT(*) AS total_rows,
                    COUNT(*) - COUNT(DISTINCT (
                        invoice, stock_code, description, quantity,
                        invoice_date, price, customer_id, country
                    )) AS exact_duplicate_excess
                FROM raw.online_retail_lines
            )
            SELECT
                (SELECT total_rows FROM combined),
                (SELECT exact_duplicate_excess FROM combined)
            """
        ).fetchone()
        dup_by_sheet = con.execute(
            """
            SELECT
                source_sheet,
                COUNT(*) AS total_rows,
                COUNT(*) - COUNT(DISTINCT (
                    invoice, stock_code, description, quantity,
                    invoice_date, price, customer_id, country
                )) AS exact_duplicate_excess
            FROM raw.online_retail_lines
            GROUP BY source_sheet
            ORDER BY source_sheet
            """
        ).fetchall()

        # 5. Mutually exclusive transaction classification breakdown (01F)
        tx_buckets = con.execute(
            """
            SELECT
                CASE
                    WHEN invoice LIKE 'C%' AND quantity < 0 AND price > 0
                        THEN 'cancellation_c_prefix_neg_qty_pos_price'
                    WHEN invoice LIKE 'C%'
                        THEN 'cancellation_c_prefix_other'
                    WHEN price < 0
                        THEN 'non_c_negative_price_adjustment'
                    WHEN quantity < 0 AND price = 0
                        THEN 'non_c_neg_qty_zero_price'
                    WHEN quantity < 0 AND price > 0
                        THEN 'non_c_neg_qty_pos_price'
                    WHEN quantity > 0 AND price = 0
                        THEN 'non_c_pos_qty_zero_price'
                    WHEN quantity > 0 AND price > 0
                        THEN 'positive_sale_candidate'
                    ELSE 'other_zero_qty'
                END AS bucket,
                COUNT(*) AS row_count,
                ROUND(SUM(CAST(quantity AS DOUBLE) * price), 2) AS sum_line_amount
            FROM raw.online_retail_lines
            GROUP BY 1
            ORDER BY row_count DESC
            """
        ).fetchall()

        # 6. Missing Customer ID impact on positive sales candidates (01F)
        missing_cust_impact = con.execute(
            """
            SELECT
                customer_id IS NOT NULL AS has_customer_id,
                COUNT(*) AS row_count,
                COUNT(DISTINCT invoice) AS distinct_invoices,
                ROUND(SUM(CAST(quantity AS DOUBLE) * price), 2) AS gross_value
            FROM raw.online_retail_lines
            WHERE invoice NOT LIKE 'C%' AND quantity > 0 AND price > 0
            GROUP BY 1
            ORDER BY 1 DESC
            """
        ).fetchall()

        # 7. Non-standard StockCode catalog (not matching 5 digits + optional letters) (01F)
        non_product_codes = con.execute(
            """
            SELECT
                stock_code,
                ANY_VALUE(description) AS sample_description,
                COUNT(*) AS row_count,
                ROUND(SUM(CASE WHEN invoice NOT LIKE 'C%' AND quantity > 0 AND price > 0
                               THEN CAST(quantity AS DOUBLE) * price ELSE 0 END), 2) AS pos_value,
                ROUND(SUM(CAST(quantity AS DOUBLE) * price), 2) AS net_value
            FROM raw.online_retail_lines
            WHERE NOT regexp_matches(UPPER(TRIM(stock_code)), '^[0-9]{5}[A-Z]*$')
            GROUP BY stock_code
            ORDER BY ABS(net_value) DESC, row_count DESC
            LIMIT 25
            """
        ).fetchall()

        # 8. Multi-description StockCode audit (01F)
        multi_desc = con.execute(
            """
            WITH per_code AS (
                SELECT stock_code, COUNT(DISTINCT TRIM(description)) AS desc_count
                FROM raw.online_retail_lines
                WHERE description IS NOT NULL AND TRIM(description) <> ''
                GROUP BY stock_code
            )
            SELECT
                COUNT(*) AS total_distinct_stock_codes,
                SUM(CASE WHEN desc_count > 1 THEN 1 ELSE 0 END) AS multi_desc_stock_codes,
                MAX(desc_count) AS max_descriptions_per_code
            FROM per_code
            """
        ).fetchone()

        # 9. Country distribution (01F)
        countries = con.execute(
            """
            SELECT
                country,
                COUNT(*) AS row_count,
                ROUND(SUM(CASE WHEN invoice NOT LIKE 'C%' AND quantity > 0 AND price > 0
                               THEN CAST(quantity AS DOUBLE) * price ELSE 0 END), 2) AS pos_value
            FROM raw.online_retail_lines
            GROUP BY country
            ORDER BY pos_value DESC
            """
        ).fetchall()

        # 10. Extreme line outliers (top 10 positive & top 10 negative) (01F)
        top_pos = con.execute(
            """
            SELECT source_sheet, invoice, stock_code, description, quantity, price,
                   ROUND(CAST(quantity AS DOUBLE) * price, 2) AS line_amount,
                   customer_id, country, CAST(invoice_date AS VARCHAR) AS invoice_date
            FROM raw.online_retail_lines
            ORDER BY line_amount DESC
            LIMIT 10
            """
        ).fetchall()
        top_neg = con.execute(
            """
            SELECT source_sheet, invoice, stock_code, description, quantity, price,
                   ROUND(CAST(quantity AS DOUBLE) * price, 2) AS line_amount,
                   customer_id, country, CAST(invoice_date AS VARCHAR) AS invoice_date
            FROM raw.online_retail_lines
            ORDER BY line_amount ASC
            LIMIT 10
            """
        ).fetchall()

        # 11. Monthly summary for initial EDA (01G)
        monthly_raw = con.execute(
            """
            SELECT
                strftime(invoice_date, '%Y-%m') AS year_month,
                COUNT(*) AS total_rows,
                COUNT(DISTINCT CASE WHEN invoice NOT LIKE 'C%' AND quantity > 0 AND price > 0
                                    THEN invoice END) AS pos_invoices,
                ROUND(SUM(CASE WHEN invoice NOT LIKE 'C%' AND quantity > 0 AND price > 0
                               THEN CAST(quantity AS DOUBLE) * price ELSE 0 END), 2) AS pos_value,
                ROUND(SUM(CASE WHEN invoice LIKE 'C%' AND quantity < 0 AND price > 0
                               THEN ABS(CAST(quantity AS DOUBLE) * price) ELSE 0 END), 2)
                    AS cancel_value
            FROM raw.online_retail_lines
            GROUP BY 1
            ORDER BY 1
            """
        ).fetchall()
    finally:
        con.close()

    return {
        "profiled_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "total_rows": total_rows,
        "columns": columns_profile,
        "quantiles": quantiles,
        "cross_sheet_overlap": {
            "window": "2010-12-01 to 2010-12-09",
            "sheet_2009_2010_rows": int(overlap_stats[0]),
            "sheet_2010_2011_rows": int(overlap_stats[1]),
            "sheet_2009_2010_distinct": int(overlap_stats[2]),
            "sheet_2010_2011_distinct": int(overlap_stats[3]),
            "shared_exact_distinct_rows": int(overlap_stats[4]),
        },
        "duplicates": {
            "combined_total_rows": int(dup_stats[0]),
            "combined_exact_duplicate_excess": int(dup_stats[1]),
            "by_sheet": [
                {
                    "source_sheet": r[0],
                    "total_rows": int(r[1]),
                    "exact_duplicate_excess": int(r[2]),
                }
                for r in dup_by_sheet
            ],
        },
        "transaction_buckets": [
            {"bucket": r[0], "row_count": int(r[1]), "sum_line_amount": float(r[2])}
            for r in tx_buckets
        ],
        "missing_customer_impact_positive_sales": [
            {
                "has_customer_id": bool(r[0]),
                "row_count": int(r[1]),
                "distinct_invoices": int(r[2]),
                "gross_value": float(r[3]),
            }
            for r in missing_cust_impact
        ],
        "non_standard_stock_codes_top25": [
            {
                "stock_code": r[0],
                "sample_description": r[1],
                "row_count": int(r[2]),
                "pos_value": float(r[3]),
                "net_value": float(r[4]),
            }
            for r in non_product_codes
        ],
        "multi_description_audit": {
            "total_distinct_stock_codes": int(multi_desc[0]),
            "multi_desc_stock_codes": int(multi_desc[1]),
            "max_descriptions_per_code": int(multi_desc[2]),
        },
        "countries": [
            {"country": r[0], "row_count": int(r[1]), "pos_value": float(r[2])}
            for r in countries
        ],
        "top_10_positive_lines": [
            {
                "source_sheet": r[0],
                "invoice": r[1],
                "stock_code": r[2],
                "description": r[3],
                "quantity": int(r[4]),
                "price": float(r[5]),
                "line_amount": float(r[6]),
                "customer_id": r[7],
                "country": r[8],
                "invoice_date": r[9],
            }
            for r in top_pos
        ],
        "top_10_negative_lines": [
            {
                "source_sheet": r[0],
                "invoice": r[1],
                "stock_code": r[2],
                "description": r[3],
                "quantity": int(r[4]),
                "price": float(r[5]),
                "line_amount": float(r[6]),
                "customer_id": r[7],
                "country": r[8],
                "invoice_date": r[9],
            }
            for r in top_neg
        ],
        "monthly_raw_summary": [
            {
                "year_month": r[0],
                "total_rows": int(r[1]),
                "pos_invoices": int(r[2]),
                "pos_value": float(r[3]),
                "cancel_value": float(r[4]),
            }
            for r in monthly_raw
        ],
    }


def render_schema_profile_md(profile: dict[str, Any]) -> str:
    """Render Task 01E Schema Profile Markdown report."""
    lines = [
        "# Task 01E — DuckDB Raw Schema Profile (`raw.online_retail_lines`)",
        "",
        f"- **Profiled at (UTC):** `{profile['profiled_at_utc']}`",
        f"- **Total rows:** `{profile['total_rows']:,}`",
        "",
        "## Column Schema, Nullability & Ranges",
        "",
        "| Column | DuckDB Type | Null Count | Null % | Distinct | Min | Max |",
        "|---|---|---:|---:|---:|---|---|",
    ]
    for c in profile["columns"]:
        lines.append(
            f"| `{c['column_name']}` | `{c['duckdb_type']}` | {c['null_count']:,} | "
            f"{c['null_pct']:.2f}% | {c['distinct_count']:,} | "
            f"`{c['min_value']}` | `{c['max_value']}` |"
        )

    lines.extend(
        [
            "",
            "## Numeric Distribution Quantiles",
            "",
            "| Field | Min | P01 | P25 | Median | P75 | P99 | Max |",
            "|---|---:|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for name, q in profile["quantiles"].items():
        lines.append(
            f"| `{name}` | {q['min']:,.2f} | {q['p01']:,.2f} | {q['p25']:,.2f} | "
            f"{q['median']:,.2f} | {q['p75']:,.2f} | {q['p99']:,.2f} | {q['max']:,.2f} |"
        )
    lines.append("")
    return "\n".join(lines)


def render_dq_profile_md(profile: dict[str, Any]) -> str:
    """Render Task 01F Data Quality Profile Markdown report."""
    ov = profile["cross_sheet_overlap"]
    dup = profile["duplicates"]
    md = profile["multi_description_audit"]

    lines = [
        "# Task 01F — Data Quality Profile (`raw.online_retail_lines`)",
        "",
        f"- **Profiled at (UTC):** `{profile['profiled_at_utc']}`",
        f"- **Total raw rows:** `{profile['total_rows']:,}`",
        "",
        "## 1. Cross-Sheet Date Overlap (`2010-12-01` to `2010-12-09`)",
        "",
        f"- Rows in `Year 2009-2010` during overlap window: **`{ov['sheet_2009_2010_rows']:,}`**"
        f" (`{ov['sheet_2009_2010_distinct']:,}` distinct)",
        f"- Rows in `Year 2010-2011` during overlap window: **`{ov['sheet_2010_2011_rows']:,}`**"
        f" (`{ov['sheet_2010_2011_distinct']:,}` distinct)",
        f"- Exact shared distinct rows across both sheets: "
        f"**`{ov['shared_exact_distinct_rows']:,}`**",
        "",
        "## 2. Exact Duplicate Rows (Across 8 Source Business Columns)",
        "",
        f"- Combined excess duplicate rows: **`{dup['combined_exact_duplicate_excess']:,}`**",
    ]
    for item in dup["by_sheet"]:
        lines.append(
            f"- `{item['source_sheet']}`: `{item['exact_duplicate_excess']:,}` excess rows "
            f"out of `{item['total_rows']:,}`"
        )

    lines.extend(
        [
            "",
            "## 3. Mutually Exclusive Transaction Classification (100% of Raw Rows)",
            "",
            "| Bucket | Row Count | % of Raw Rows | Sum of Line Amount (GBP) |",
            "|---|---:|---:|---:|",
        ]
    )
    total = profile["total_rows"]
    for b in profile["transaction_buckets"]:
        pct = b["row_count"] / total * 100 if total else 0.0
        lines.append(
            f"| `{b['bucket']}` | {b['row_count']:,} | {pct:.2f}% | {b['sum_line_amount']:,.2f} |"
        )

    lines.extend(
        [
            "",
            "## 4. Missing `customer_id` Impact on Positive Sales Candidates",
            "",
            "| Has `customer_id` | Row Count | Distinct Invoices | Gross Value (GBP) | % Value |",
            "|---|---:|---:|---:|---:|",
        ]
    )
    tot_val = sum(r["gross_value"] for r in profile["missing_customer_impact_positive_sales"])
    for r in profile["missing_customer_impact_positive_sales"]:
        vpct = r["gross_value"] / tot_val * 100 if tot_val else 0.0
        lines.append(
            f"| `{r['has_customer_id']}` | {r['row_count']:,} | {r['distinct_invoices']:,} | "
            f"{r['gross_value']:,.2f} | {vpct:.2f}% |"
        )

    lines.extend(
        [
            "",
            "## 5. Multi-Description `stock_code` Summary",
            "",
            f"- Distinct `stock_code` with non-null description: "
            f"`{md['total_distinct_stock_codes']:,}`",
            f"- `stock_code` with >1 distinct description: "
            f"**`{md['multi_desc_stock_codes']:,}`** "
            f"(max `{md['max_descriptions_per_code']}` descriptions for a single code)",
            "",
            "## 6. Top 25 Non-Standard `stock_code` Values (Potential Non-Product / Fee Codes)",
            "",
            "| `stock_code` | Sample Description | Rows | Positive Value (GBP) | Net Value (GBP) |",
            "|---|---|---:|---:|---:|",
        ]
    )
    for item in profile["non_standard_stock_codes_top25"]:
        lines.append(
            f"| `{item['stock_code']}` | `{item['sample_description']}` | "
            f"{item['row_count']:,} | {item['pos_value']:,.2f} | {item['net_value']:,.2f} |"
        )

    lines.extend(
        [
            "",
            f"## 7. Distinct `country` Values (`{len(profile['countries'])}` Total)",
            "",
            "| Country | Rows | Positive Value (GBP) |",
            "|---|---:|---:|",
        ]
    )
    for c in profile["countries"][:15]:
        lines.append(f"| `{c['country']}` | {c['row_count']:,} | {c['pos_value']:,.2f} |")
    if len(profile["countries"]) > 15:
        others = ", ".join(f"`{c['country']}`" for c in profile["countries"][15:])
        lines.append(f"\n*Remaining countries ({len(profile['countries']) - 15}):* {others}")

    lines.extend(
        [
            "",
            "## 8. Extreme Line Outliers (Top 5 Positive & Top 5 Negative)",
            "",
            "| Type | Sheet | Invoice | StockCode | Qty | Price | Line Amount (GBP) | Country |",
            "|---|---|---|---|---:|---:|---:|---|",
        ]
    )
    for r in profile["top_10_positive_lines"][:5]:
        lines.append(
            f"| Positive | `{r['source_sheet']}` | `{r['invoice']}` | `{r['stock_code']}` | "
            f"{r['quantity']:,} | {r['price']:,.2f} | {r['line_amount']:,.2f} | `{r['country']}` |"
        )
    for r in profile["top_10_negative_lines"][:5]:
        lines.append(
            f"| Negative | `{r['source_sheet']}` | `{r['invoice']}` | `{r['stock_code']}` | "
            f"{r['quantity']:,} | {r['price']:,.2f} | {r['line_amount']:,.2f} | `{r['country']}` |"
        )
    lines.append("")
    return "\n".join(lines)


def run_profiling() -> tuple[Path, Path, Path, dict[str, Any]]:
    """Run DuckDB profiling and write JSON + Markdown reports."""
    root = get_project_root()
    proj_cfg = load_project_config()["paths"]
    db_path = root / proj_cfg["database_file"]

    profile = profile_raw_table(db_path)

    json_path = root / "reports" / "profiling" / "01e_01f_raw_profile.json"
    schema_md_path = root / "reports" / "profiling" / "01e-schema-profile.md"
    dq_md_path = root / "reports" / "data-quality" / "01f-data-quality-profile.md"

    json_path.parent.mkdir(parents=True, exist_ok=True)
    dq_md_path.parent.mkdir(parents=True, exist_ok=True)

    json_path.write_text(json.dumps(profile, indent=2), encoding="utf-8")
    schema_md_path.write_text(render_schema_profile_md(profile), encoding="utf-8")
    dq_md_path.write_text(render_dq_profile_md(profile), encoding="utf-8")
    return json_path, schema_md_path, dq_md_path, profile


if __name__ == "__main__":
    j_out, s_out, dq_out, res = run_profiling()
    print(f"Profile JSON: {j_out}")
    print(f"Schema MD:    {s_out}")
    print(f"DQ MD:        {dq_out}")
    print(f"Total rows profiled: {res['total_rows']:,}")
