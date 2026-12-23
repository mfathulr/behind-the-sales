-- Phase 03: Governed Executive KPI Summary View (KPI-001 through KPI-010)
-- Single source of truth for top-level portfolio scorecard & Tableau reconciliation.

CREATE OR REPLACE VIEW metrics.kpi_executive_summary AS
WITH fact_totals AS (
    SELECT
        CAST(
            SUM(CASE WHEN record_category = 'eligible_sale' THEN line_amount ELSE 0 END)
            AS DECIMAL(18, 2)
        ) AS gross_sales,
        CAST(
            SUM(CASE WHEN record_category = 'cancellation' THEN ABS(line_amount) ELSE 0 END)
            AS DECIMAL(18, 2)
        ) AS cancellation_value,
        COUNT(DISTINCT CASE WHEN record_category = 'eligible_sale' THEN invoice_no END)
            AS orders,
        COUNT(DISTINCT CASE WHEN record_category = 'cancellation' THEN invoice_no END)
            AS cancellation_invoices,
        SUM(CASE WHEN record_category = 'eligible_sale' THEN quantity ELSE 0 END)
            AS units_sold,
        COUNT(
            DISTINCT CASE
                WHEN record_category = 'eligible_sale' AND is_identified_customer
                    THEN customer_id
            END
        ) AS active_customers,
        CAST(
            SUM(
                CASE
                    WHEN record_category = 'eligible_sale' AND NOT is_identified_customer
                        THEN line_amount
                    ELSE 0
                END
            ) AS DECIMAL(18, 2)
        ) AS unidentified_gross_sales
    FROM core.fact_sales_lines
),
repeat_stats AS (
    SELECT
        COUNT(*) AS total_identified_buyers,
        SUM(CASE WHEN is_repeat_customer THEN 1 ELSE 0 END) AS repeat_customers
    FROM marts.mart_customer_summary
),
yoy_11m AS (
    SELECT
        SUM(CASE WHEN year = 2010 THEN CAST(gross_sales AS DOUBLE) ELSE 0 END) AS gs_2010,
        SUM(CASE WHEN year = 2011 THEN CAST(gross_sales AS DOUBLE) ELSE 0 END) AS gs_2011,
        SUM(CASE WHEN year = 2010 THEN orders ELSE 0 END) AS ord_2010,
        SUM(CASE WHEN year = 2011 THEN orders ELSE 0 END) AS ord_2011
    FROM marts.mart_sales_monthly
    WHERE month BETWEEN 1 AND 11 AND year IN (2010, 2011)
),
cancel_top2 AS (
    SELECT SUM(CAST(cancellation_value AS DOUBLE)) AS top2_cancel
    FROM (
        SELECT cancellation_value
        FROM marts.mart_cancellations_invoices
        ORDER BY cancellation_value DESC
        LIMIT 2
    )
)
SELECT
    f.gross_sales,
    f.cancellation_value,
    CAST(f.gross_sales - f.cancellation_value AS DECIMAL(18, 2)) AS net_sales_proxy,
    ROUND(
        CAST(f.cancellation_value AS DOUBLE) / NULLIF(CAST(f.gross_sales AS DOUBLE), 0), 6
    ) AS cancellation_rate,
    ROUND(
        (CAST(f.cancellation_value AS DOUBLE) - c2.top2_cancel)
        / NULLIF(CAST(f.gross_sales AS DOUBLE) - c2.top2_cancel, 0),
        6
    ) AS cancel_rate_ex_top2,
    ROUND((y.gs_2011 - y.gs_2010) / NULLIF(y.gs_2010, 0), 6) AS yoy_gross_sales_pct,
    ROUND((CAST(y.ord_2011 AS DOUBLE) - y.ord_2010) / NULLIF(y.ord_2010, 0), 6) AS yoy_orders_pct,
    ROUND(
        ((y.gs_2011 / NULLIF(y.ord_2011, 0)) - (y.gs_2010 / NULLIF(y.ord_2010, 0)))
        / NULLIF(y.gs_2010 / NULLIF(y.ord_2010, 0), 0),
        6
    ) AS yoy_aov_pct,
    f.orders,
    f.cancellation_invoices,
    f.units_sold,
    ROUND(CAST(f.gross_sales AS DOUBLE) / NULLIF(f.orders, 0), 2) AS aov,
    ROUND(CAST(f.gross_sales AS DOUBLE) / NULLIF(f.units_sold, 0), 4) AS asp,
    f.active_customers,
    r.repeat_customers,
    ROUND(CAST(r.repeat_customers AS DOUBLE) / NULLIF(r.total_identified_buyers, 0), 6)
        AS repeat_customer_rate,
    f.unidentified_gross_sales,
    ROUND(
        CAST(f.unidentified_gross_sales AS DOUBLE) / NULLIF(CAST(f.gross_sales AS DOUBLE), 0), 6
    ) AS unidentified_sales_share
FROM fact_totals f
CROSS JOIN repeat_stats r
CROSS JOIN yoy_11m y
CROSS JOIN cancel_top2 c2;
