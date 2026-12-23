-- Phase 03: Monthly sales & cancellation performance mart (BR-001, BR-007)
-- Grain: 1 row per year_month

CREATE OR REPLACE TABLE marts.mart_sales_monthly AS
WITH monthly_base AS (
    SELECT
        d.year_month,
        d.year,
        d.month,
        BOOL_OR(d.is_partial_month) AS is_partial_month,
        CAST(
            SUM(CASE WHEN f.record_category = 'eligible_sale' THEN f.line_amount ELSE 0 END)
            AS DECIMAL(18, 2)
        ) AS gross_sales,
        CAST(
            SUM(CASE WHEN f.record_category = 'cancellation' THEN ABS(f.line_amount) ELSE 0 END)
            AS DECIMAL(18, 2)
        ) AS cancellation_value,
        COUNT(DISTINCT CASE WHEN f.record_category = 'eligible_sale' THEN f.invoice_no END)
            AS orders,
        COUNT(DISTINCT CASE WHEN f.record_category = 'cancellation' THEN f.invoice_no END)
            AS cancellation_invoices,
        SUM(CASE WHEN f.record_category = 'eligible_sale' THEN f.quantity ELSE 0 END)
            AS units_sold,
        COUNT(
            DISTINCT CASE
                WHEN f.record_category = 'eligible_sale' AND f.is_identified_customer
                    THEN f.customer_id
            END
        ) AS active_customers,
        CAST(
            SUM(
                CASE
                    WHEN f.record_category = 'eligible_sale' AND f.is_identified_customer
                        THEN f.line_amount
                    ELSE 0
                END
            ) AS DECIMAL(18, 2)
        ) AS identified_gross_sales,
        CAST(
            SUM(
                CASE
                    WHEN f.record_category = 'eligible_sale' AND NOT f.is_identified_customer
                        THEN f.line_amount
                    ELSE 0
                END
            ) AS DECIMAL(18, 2)
        ) AS unidentified_gross_sales
    FROM core.fact_sales_lines f
    INNER JOIN core.dim_date d ON f.date_key = d.date_key
    GROUP BY d.year_month, d.year, d.month
),
with_derived AS (
    SELECT
        *,
        CAST(gross_sales - cancellation_value AS DECIMAL(18, 2)) AS net_sales_proxy,
        ROUND(
            CAST(cancellation_value AS DOUBLE) / NULLIF(CAST(gross_sales AS DOUBLE), 0), 6
        ) AS cancellation_rate,
        ROUND(CAST(gross_sales AS DOUBLE) / NULLIF(orders, 0), 2) AS aov,
        ROUND(CAST(gross_sales AS DOUBLE) / NULLIF(units_sold, 0), 4) AS asp,
        ROUND(
            CAST(unidentified_gross_sales AS DOUBLE) / NULLIF(CAST(gross_sales AS DOUBLE), 0), 6
        ) AS unidentified_sales_share,
        LAG(gross_sales, 1) OVER (ORDER BY year_month) AS prev_month_gross_sales,
        LAG(gross_sales, 12) OVER (ORDER BY year_month) AS prev_year_gross_sales
    FROM monthly_base
)
SELECT
    year_month,
    year,
    month,
    is_partial_month,
    is_partial_month AS is_partial_period,
    CASE
        WHEN is_partial_month THEN 'Partial (s.d. 9 Des)'
        ELSE 'Full Month'
    END AS period_status,
    gross_sales,
    cancellation_value,
    net_sales_proxy,
    cancellation_rate,
    orders,
    cancellation_invoices,
    units_sold,
    aov,
    asp,
    active_customers,
    identified_gross_sales,
    unidentified_gross_sales,
    unidentified_sales_share,
    CASE
        WHEN is_partial_month THEN NULL
        ELSE CAST(gross_sales - prev_month_gross_sales AS DECIMAL(18, 2))
    END AS mom_gross_sales_delta,
    CASE
        WHEN is_partial_month THEN NULL
        ELSE ROUND(
            (CAST(gross_sales AS DOUBLE) - CAST(prev_month_gross_sales AS DOUBLE))
            / NULLIF(CAST(prev_month_gross_sales AS DOUBLE), 0),
            6
        )
    END AS mom_gross_sales_growth,
    CASE
        WHEN is_partial_month THEN NULL
        ELSE ROUND(
            (CAST(gross_sales AS DOUBLE) - CAST(prev_year_gross_sales AS DOUBLE))
            / NULLIF(CAST(prev_year_gross_sales AS DOUBLE), 0),
            6
        )
    END AS yoy_gross_sales_growth
FROM with_derived
ORDER BY year_month;
