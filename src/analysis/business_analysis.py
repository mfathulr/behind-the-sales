"""Phase 04 Business Analysis runner: queries governed DuckDB marts for BR-001..BR-007."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import duckdb

from src.config import get_project_root, load_project_config


def collect_business_analysis_evidence(db_path: Path) -> dict[str, Any]:
    """Query governed marts and core facts to extract verified evidence for BR-001..BR-007."""
    con = duckdb.connect(str(db_path), read_only=True)
    try:
        # Executive baseline
        exec_cols = [
            d[0] for d in con.execute("DESCRIBE metrics.kpi_executive_summary").fetchall()
        ]
        exec_row = con.execute("SELECT * FROM metrics.kpi_executive_summary").fetchone()
        executive = {
            c: (float(v) if hasattr(v, "__float__") and not isinstance(v, int) else v)
            for c, v in zip(exec_cols, exec_row)
        }

        # BR-001: Monthly sales trends, YoY full-month comparison, median vs mean AOV
        monthly = con.execute(
            """
            SELECT year_month, is_partial_month,
                   CAST(gross_sales AS DOUBLE), CAST(cancellation_value AS DOUBLE),
                   CAST(net_sales_proxy AS DOUBLE), cancellation_rate,
                   orders, units_sold, aov, asp, active_customers,
                   mom_gross_sales_growth, yoy_gross_sales_growth
            FROM marts.mart_sales_monthly
            ORDER BY year_month
            """
        ).fetchall()

        yoy_11m = con.execute(
            """
            SELECT
                year,
                COUNT(*) AS full_months,
                ROUND(SUM(CAST(gross_sales AS DOUBLE)), 2) AS gross_sales,
                ROUND(SUM(CAST(net_sales_proxy AS DOUBLE)), 2) AS net_sales_proxy,
                SUM(orders) AS orders,
                SUM(units_sold) AS units_sold
            FROM marts.mart_sales_monthly
            WHERE month BETWEEN 1 AND 11 AND year IN (2010, 2011)
            GROUP BY year
            ORDER BY year
            """
        ).fetchall()

        order_dist = con.execute(
            """
            WITH inv AS (
                SELECT invoice_no, CAST(SUM(line_amount) AS DOUBLE) AS order_val
                FROM core.fact_sales_lines
                WHERE record_category = 'eligible_sale'
                GROUP BY invoice_no
            )
            SELECT
                ROUND(AVG(order_val), 2),
                ROUND(QUANTILE_CONT(order_val, 0.50), 2),
                ROUND(QUANTILE_CONT(order_val, 0.90), 2),
                ROUND(QUANTILE_CONT(order_val, 0.99), 2),
                ROUND(MAX(order_val), 2)
            FROM inv
            """
        ).fetchone()

        # BR-002: Product Pareto & top 15 products
        pareto_tiers = con.execute(
            """
            SELECT
                pareto_tier,
                COUNT(*) AS sku_count,
                ROUND(SUM(CAST(gross_sales AS DOUBLE)), 2) AS gross_sales,
                ROUND(SUM(product_contribution_pct) * 100, 2) AS share_pct
            FROM marts.mart_product_performance
            GROUP BY pareto_tier
            ORDER BY gross_sales DESC
            """
        ).fetchall()

        top_products = con.execute(
            """
            SELECT revenue_rank, stock_code_norm, canonical_description,
                   CAST(gross_sales AS DOUBLE), units_sold, orders, asp,
                   ROUND(product_contribution_pct * 100, 2),
                   ROUND(cumulative_revenue_pct * 100, 2)
            FROM marts.mart_product_performance
            ORDER BY revenue_rank
            LIMIT 15
            """
        ).fetchall()

        # BR-003: Customer concentration & RFM segments
        cust_conc = con.execute(
            """
            WITH ranked AS (
                SELECT
                    customer_id,
                    CAST(gross_sales AS DOUBLE) AS gross_sales,
                    ROW_NUMBER() OVER (ORDER BY gross_sales DESC) AS rn,
                    COUNT(*) OVER () AS n_cust,
                    SUM(CAST(gross_sales AS DOUBLE)) OVER () AS total_id_sales
                FROM marts.mart_customer_summary
            )
            SELECT
                ROUND(SUM(CASE WHEN rn <= 10 THEN gross_sales ELSE 0 END)
                      / MAX(total_id_sales) * 100, 2) AS top_10_pct,
                ROUND(SUM(CASE WHEN rn <= CEIL(n_cust * 0.01) THEN gross_sales ELSE 0 END)
                      / MAX(total_id_sales) * 100, 2) AS top_1pct_share,
                ROUND(SUM(CASE WHEN rn <= CEIL(n_cust * 0.10) THEN gross_sales ELSE 0 END)
                      / MAX(total_id_sales) * 100, 2) AS top_10pct_share,
                ROUND(SUM(CASE WHEN rn <= CEIL(n_cust * 0.20) THEN gross_sales ELSE 0 END)
                      / MAX(total_id_sales) * 100, 2) AS top_20pct_share,
                MAX(n_cust) AS total_identified_buyers,
                ROUND(MAX(total_id_sales), 2) AS total_identified_sales
            FROM ranked
            """
        ).fetchone()

        rfm_segments = con.execute(
            """
            SELECT
                rfm_segment,
                COUNT(*) AS customers,
                ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 2) AS customer_share_pct,
                ROUND(SUM(CAST(gross_sales AS DOUBLE)), 2) AS gross_sales,
                ROUND(SUM(CAST(gross_sales AS DOUBLE)) * 100.0
                      / SUM(SUM(CAST(gross_sales AS DOUBLE))) OVER (), 2) AS revenue_share_pct,
                ROUND(AVG(order_count), 2) AS avg_orders,
                ROUND(AVG(recency_days), 1) AS avg_recency_days,
                ROUND(AVG(CAST(gross_sales AS DOUBLE)), 2) AS avg_ltv
            FROM marts.mart_customer_summary
            GROUP BY rfm_segment
            ORDER BY gross_sales DESC
            """
        ).fetchall()

        top_customers = con.execute(
            """
            SELECT revenue_rank, customer_id, primary_country, order_count,
                   CAST(gross_sales AS DOUBLE), CAST(cancellation_value AS DOUBLE),
                   CAST(net_sales_proxy AS DOUBLE), rfm_segment
            FROM marts.mart_customer_summary
            ORDER BY revenue_rank
            LIMIT 10
            """
        ).fetchall()

        # BR-004: Repeat purchase & Cohort Retention (excluding partial & left-censored in avg)
        repeat_split = con.execute(
            """
            SELECT
                is_repeat_customer,
                COUNT(*) AS customers,
                ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 2) AS cust_share_pct,
                ROUND(SUM(CAST(gross_sales AS DOUBLE)), 2) AS gross_sales,
                ROUND(SUM(CAST(gross_sales AS DOUBLE)) * 100.0
                      / SUM(SUM(CAST(gross_sales AS DOUBLE))) OVER (), 2) AS rev_share_pct,
                ROUND(AVG(order_count), 2) AS avg_orders
            FROM marts.mart_customer_summary
            GROUP BY is_repeat_customer
            ORDER BY is_repeat_customer DESC
            """
        ).fetchall()

        cohort_avg_retention = con.execute(
            """
            SELECT
                tenure_month,
                COUNT(*) AS cohorts_observed,
                ROUND(AVG(retention_rate) * 100, 2) AS avg_retention_pct,
                ROUND(
                    SUM(active_customers) * 100.0 / NULLIF(SUM(cohort_size), 0), 2
                ) AS weighted_retention_pct
            FROM marts.mart_cohort_retention
            WHERE NOT is_left_censored_cohort
              AND NOT is_partial_activity_month
              AND tenure_month IN (0, 1, 2, 3, 6, 9, 12, 18)
            GROUP BY tenure_month
            ORDER BY tenure_month
            """
        ).fetchall()

        dec09_cohort = con.execute(
            """
            SELECT tenure_month, cohort_size, active_customers,
                   ROUND(retention_rate * 100, 2)
            FROM marts.mart_cohort_retention
            WHERE cohort_month = '2009-12'
              AND tenure_month IN (0, 1, 3, 6, 12, 18, 23)
            ORDER BY tenure_month
            """
        ).fetchall()

        # BR-005: Market Basket (top pairs overall + sensitivity excluding large wholesale baskets)
        top_basket_pairs = con.execute(
            """
            SELECT stock_code_a, description_a, stock_code_b, description_b,
                   co_occurrence_orders, ROUND(support * 100, 2),
                   ROUND(confidence_a_to_b * 100, 2), ROUND(confidence_b_to_a * 100, 2),
                   lift
            FROM marts.mart_product_basket
            ORDER BY co_occurrence_orders DESC
            LIMIT 15
            """
        ).fetchall()

        top_lift_pairs = con.execute(
            """
            SELECT stock_code_a, description_a, stock_code_b, description_b,
                   co_occurrence_orders, ROUND(support * 100, 2),
                   ROUND(confidence_a_to_b * 100, 2), lift
            FROM marts.mart_product_basket
            WHERE co_occurrence_orders >= 100
            ORDER BY lift DESC
            LIMIT 10
            """
        ).fetchall()

        basket_size_stats = con.execute(
            """
            WITH b AS (
                SELECT invoice_no, COUNT(DISTINCT stock_code_norm) AS distinct_skus
                FROM core.fact_sales_lines
                WHERE record_category = 'eligible_sale'
                GROUP BY invoice_no
            )
            SELECT
                COUNT(*) AS total_orders,
                SUM(CASE WHEN distinct_skus >= 2 THEN 1 ELSE 0 END) AS multi_item_orders,
                ROUND(AVG(distinct_skus), 2) AS avg_skus,
                ROUND(QUANTILE_CONT(distinct_skus, 0.50), 1) AS median_skus,
                ROUND(QUANTILE_CONT(distinct_skus, 0.95), 1) AS p95_skus,
                MAX(distinct_skus) AS max_skus
            FROM b
            """
        ).fetchone()

        # BR-006: Geography (UK vs International + Top 12 countries)
        market_split = con.execute(
            """
            SELECT
                market_group,
                COUNT(*) AS countries,
                ROUND(SUM(CAST(gross_sales AS DOUBLE)), 2) AS gross_sales,
                ROUND(SUM(country_revenue_share) * 100, 2) AS rev_share_pct,
                SUM(orders) AS orders,
                ROUND(SUM(CAST(gross_sales AS DOUBLE)) / NULLIF(SUM(orders), 0), 2) AS aov,
                SUM(active_customers) AS active_customers
            FROM marts.mart_geography
            GROUP BY market_group
            ORDER BY gross_sales DESC
            """
        ).fetchall()

        top_countries = con.execute(
            """
            SELECT country, market_group, is_ambiguous_label,
                   CAST(gross_sales AS DOUBLE), ROUND(country_revenue_share * 100, 2),
                   orders, active_customers, aov, ROUND(cancellation_rate * 100, 2)
            FROM marts.mart_geography
            ORDER BY gross_sales DESC
            LIMIT 12
            """
        ).fetchall()

        # BR-007: Cancellations & outlier sensitivity
        top_cancel_invoices = con.execute(
            """
            SELECT invoice_no, year_month, country, customer_id,
                   cancelled_lines, cancelled_units, CAST(cancellation_value AS DOUBLE)
            FROM marts.mart_cancellations_invoices
            ORDER BY cancellation_value DESC
            LIMIT 10
            """
        ).fetchall()

        cancel_sensitivity = con.execute(
            """
            WITH tot AS (
                SELECT
                    CAST(gross_sales AS DOUBLE) AS gross_sales,
                    CAST(cancellation_value AS DOUBLE) AS total_cancel
                FROM metrics.kpi_executive_summary
            ),
            top2 AS (
                SELECT SUM(CAST(cancellation_value AS DOUBLE)) AS top2_cancel
                FROM (
                    SELECT cancellation_value
                    FROM marts.mart_cancellations_invoices
                    ORDER BY cancellation_value DESC
                    LIMIT 2
                )
            ),
            top10 AS (
                SELECT SUM(CAST(cancellation_value AS DOUBLE)) AS top10_cancel
                FROM (
                    SELECT cancellation_value
                    FROM marts.mart_cancellations_invoices
                    ORDER BY cancellation_value DESC
                    LIMIT 10
                )
            )
            SELECT
                t.total_cancel,
                t2.top2_cancel,
                ROUND(t2.top2_cancel / t.total_cancel * 100, 2) AS top2_share_of_cancels,
                ROUND((t.total_cancel - t2.top2_cancel) / (t.gross_sales - t2.top2_cancel) * 100, 2)
                    AS cancel_rate_ex_top2,
                t10.top10_cancel,
                ROUND(t10.top10_cancel / t.total_cancel * 100, 2) AS top10_share_of_cancels
            FROM tot t CROSS JOIN top2 t2 CROSS JOIN top10 t10
            """
        ).fetchone()

        top_cancelled_products = con.execute(
            """
            SELECT stock_code_norm, canonical_description,
                   CAST(gross_sales AS DOUBLE), CAST(cancellation_value AS DOUBLE),
                   cancellation_invoices, ROUND(cancellation_rate * 100, 2)
            FROM marts.mart_product_performance
            ORDER BY cancellation_value DESC
            LIMIT 10
            """
        ).fetchall()
    finally:
        con.close()

    return {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "executive": executive,
        "br001": {
            "monthly": [
                {
                    "year_month": r[0],
                    "is_partial_month": bool(r[1]),
                    "gross_sales": r[2],
                    "cancellation_value": r[3],
                    "net_sales_proxy": r[4],
                    "cancellation_rate_pct": round(r[5] * 100, 2) if r[5] is not None else 0.0,
                    "orders": int(r[6]),
                    "units_sold": int(r[7]),
                    "aov": r[8],
                    "asp": r[9],
                    "active_customers": int(r[10]),
                    "mom_pct": round(r[11] * 100, 2) if r[11] is not None else None,
                    "yoy_pct": round(r[12] * 100, 2) if r[12] is not None else None,
                }
                for r in monthly
            ],
            "yoy_jan_nov": [
                {
                    "year": int(r[0]),
                    "full_months": int(r[1]),
                    "gross_sales": r[2],
                    "net_sales_proxy": r[3],
                    "orders": int(r[4]),
                    "units_sold": int(r[5]),
                }
                for r in yoy_11m
            ],
            "order_value_distribution": {
                "mean_aov": order_dist[0],
                "median_order_value": order_dist[1],
                "p90_order_value": order_dist[2],
                "p99_order_value": order_dist[3],
                "max_order_value": order_dist[4],
            },
        },
        "br002": {
            "pareto_tiers": [
                {
                    "tier": r[0],
                    "sku_count": int(r[1]),
                    "gross_sales": r[2],
                    "share_pct": r[3],
                }
                for r in pareto_tiers
            ],
            "top_products": [
                {
                    "rank": int(r[0]),
                    "stock_code": r[1],
                    "description": r[2],
                    "gross_sales": r[3],
                    "units_sold": int(r[4]),
                    "orders": int(r[5]),
                    "asp": r[6],
                    "share_pct": r[7],
                    "cum_pct": r[8],
                }
                for r in top_products
            ],
        },
        "br003": {
            "concentration": {
                "top_10_customers_share_pct": cust_conc[0],
                "top_1pct_customers_share_pct": cust_conc[1],
                "top_10pct_customers_share_pct": cust_conc[2],
                "top_20pct_customers_share_pct": cust_conc[3],
                "total_identified_buyers": int(cust_conc[4]),
                "total_identified_sales": cust_conc[5],
            },
            "rfm_segments": [
                {
                    "segment": r[0],
                    "customers": int(r[1]),
                    "customer_share_pct": r[2],
                    "gross_sales": r[3],
                    "revenue_share_pct": r[4],
                    "avg_orders": r[5],
                    "avg_recency_days": r[6],
                    "avg_ltv": r[7],
                }
                for r in rfm_segments
            ],
            "top_customers": [
                {
                    "rank": int(r[0]),
                    "customer_id": r[1],
                    "country": r[2],
                    "orders": int(r[3]),
                    "gross_sales": r[4],
                    "cancellation_value": r[5],
                    "net_sales_proxy": r[6],
                    "rfm_segment": r[7],
                }
                for r in top_customers
            ],
        },
        "br004": {
            "repeat_split": [
                {
                    "is_repeat": bool(r[0]),
                    "customers": int(r[1]),
                    "cust_share_pct": r[2],
                    "gross_sales": r[3],
                    "rev_share_pct": r[4],
                    "avg_orders": r[5],
                }
                for r in repeat_split
            ],
            "cohort_retention_milestones": [
                {
                    "tenure_month": int(r[0]),
                    "cohorts_observed": int(r[1]),
                    "avg_retention_pct": r[2],
                    "weighted_retention_pct": r[3],
                }
                for r in cohort_avg_retention
            ],
            "dec09_left_censored_cohort": [
                {
                    "tenure_month": int(r[0]),
                    "cohort_size": int(r[1]),
                    "active_customers": int(r[2]),
                    "retention_pct": r[3],
                }
                for r in dec09_cohort
            ],
        },
        "br005": {
            "basket_size_stats": {
                "total_orders": int(basket_size_stats[0]),
                "multi_item_orders": int(basket_size_stats[1]),
                "avg_skus_per_order": basket_size_stats[2],
                "median_skus_per_order": basket_size_stats[3],
                "p95_skus_per_order": basket_size_stats[4],
                "max_skus_per_order": int(basket_size_stats[5]),
            },
            "top_pairs_by_cooccurrence": [
                {
                    "code_a": r[0],
                    "desc_a": r[1],
                    "code_b": r[2],
                    "desc_b": r[3],
                    "co_orders": int(r[4]),
                    "support_pct": r[5],
                    "conf_a_to_b_pct": r[6],
                    "conf_b_to_a_pct": r[7],
                    "lift": r[8],
                }
                for r in top_basket_pairs
            ],
            "top_pairs_by_lift_min100": [
                {
                    "code_a": r[0],
                    "desc_a": r[1],
                    "code_b": r[2],
                    "desc_b": r[3],
                    "co_orders": int(r[4]),
                    "support_pct": r[5],
                    "conf_a_to_b_pct": r[6],
                    "lift": r[7],
                }
                for r in top_lift_pairs
            ],
        },
        "br006": {
            "market_split": [
                {
                    "market_group": r[0],
                    "countries": int(r[1]),
                    "gross_sales": r[2],
                    "rev_share_pct": r[3],
                    "orders": int(r[4]),
                    "aov": r[5],
                    "active_customers": int(r[6]),
                }
                for r in market_split
            ],
            "top_countries": [
                {
                    "country": r[0],
                    "market_group": r[1],
                    "is_ambiguous": bool(r[2]),
                    "gross_sales": r[3],
                    "share_pct": r[4],
                    "orders": int(r[5]),
                    "active_customers": int(r[6]),
                    "aov": r[7],
                    "cancel_rate_pct": r[8],
                }
                for r in top_countries
            ],
        },
        "br007": {
            "sensitivity": {
                "total_cancel": cancel_sensitivity[0],
                "top2_cancel": cancel_sensitivity[1],
                "top2_share_of_cancels_pct": cancel_sensitivity[2],
                "cancel_rate_ex_top2_pct": cancel_sensitivity[3],
                "top10_cancel": cancel_sensitivity[4],
                "top10_share_of_cancels_pct": cancel_sensitivity[5],
            },
            "top_cancel_invoices": [
                {
                    "invoice_no": r[0],
                    "year_month": r[1],
                    "country": r[2],
                    "customer_id": r[3],
                    "lines": int(r[4]),
                    "units": int(r[5]),
                    "value": r[6],
                }
                for r in top_cancel_invoices
            ],
            "top_cancelled_products": [
                {
                    "stock_code": r[0],
                    "description": r[1],
                    "gross_sales": r[2],
                    "cancel_value": r[3],
                    "cancel_invoices": int(r[4]),
                    "cancel_rate_pct": r[5],
                }
                for r in top_cancelled_products
            ],
        },
    }


def run_evidence_extraction() -> tuple[Path, dict[str, Any]]:
    """Extract Phase 04 evidence JSON from DuckDB marts."""
    root = get_project_root()
    db_path = root / load_project_config()["paths"]["database_file"]
    evidence = collect_business_analysis_evidence(db_path)

    out_dir = root / "reports" / "business-analysis"
    out_dir.mkdir(parents=True, exist_ok=True)
    json_path = out_dir / "00-business-analysis-evidence.json"
    json_path.write_text(json.dumps(evidence, indent=2), encoding="utf-8")
    return json_path, evidence


if __name__ == "__main__":
    out_path, res = run_evidence_extraction()
    print(f"Evidence JSON written to: {out_path}")
    print(f"Gross Sales: £{res['executive']['gross_sales']:,.2f}")
    print(f"YoY Jan-Nov 2010 vs 2011: {res['br001']['yoy_jan_nov']}")
    print(f"Pareto tiers: {res['br002']['pareto_tiers']}")
    print(f"Customer concentration: {res['br003']['concentration']}")
    print(f"Cancel sensitivity: {res['br007']['sensitivity']}")
