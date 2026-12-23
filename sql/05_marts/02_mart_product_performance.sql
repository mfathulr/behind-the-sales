-- Phase 03: Product performance & Pareto concentration mart (BR-002)
-- Grain: 1 row per product (stock_code_norm) with eligible_sale or cancellation activity

CREATE OR REPLACE TABLE marts.mart_product_performance AS
WITH prod_agg AS (
    SELECT
        f.stock_code_norm,
        p.canonical_description,
        p.short_label,
        CAST(
            SUM(CASE WHEN f.record_category = 'eligible_sale' THEN f.line_amount ELSE 0 END)
            AS DECIMAL(18, 2)
        ) AS gross_sales,
        CAST(
            SUM(CASE WHEN f.record_category = 'cancellation' THEN ABS(f.line_amount) ELSE 0 END)
            AS DECIMAL(18, 2)
        ) AS cancellation_value,
        SUM(CASE WHEN f.record_category = 'eligible_sale' THEN f.quantity ELSE 0 END)
            AS units_sold,
        COUNT(DISTINCT CASE WHEN f.record_category = 'eligible_sale' THEN f.invoice_no END)
            AS orders,
        COUNT(DISTINCT CASE WHEN f.record_category = 'cancellation' THEN f.invoice_no END)
            AS cancellation_invoices
    FROM core.fact_sales_lines f
    INNER JOIN core.dim_product p ON f.stock_code_norm = p.stock_code_norm
    WHERE f.record_category IN ('eligible_sale', 'cancellation')
    GROUP BY f.stock_code_norm, p.canonical_description, p.short_label
),
ranked AS (
    SELECT
        *,
        CAST(gross_sales - cancellation_value AS DECIMAL(18, 2)) AS net_sales_proxy,
        ROUND(CAST(gross_sales AS DOUBLE) / NULLIF(units_sold, 0), 4) AS asp,
        ROUND(
            CAST(cancellation_value AS DOUBLE) / NULLIF(CAST(gross_sales AS DOUBLE), 0), 6
        ) AS cancellation_rate,
        ROW_NUMBER() OVER (ORDER BY gross_sales DESC, stock_code_norm ASC) AS revenue_rank,
        CAST(gross_sales AS DOUBLE) / NULLIF(SUM(CAST(gross_sales AS DOUBLE)) OVER (), 0)
            AS product_contribution_pct,
        SUM(CAST(gross_sales AS DOUBLE)) OVER (
            ORDER BY gross_sales DESC, stock_code_norm ASC
            ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
        ) / NULLIF(SUM(CAST(gross_sales AS DOUBLE)) OVER (), 0) AS cumulative_revenue_pct
    FROM prod_agg
)
SELECT
    stock_code_norm,
    canonical_description,
    short_label,
    revenue_rank,
    gross_sales,
    cancellation_value,
    net_sales_proxy,
    cancellation_rate,
    units_sold,
    orders,
    cancellation_invoices,
    asp,
    ROUND(product_contribution_pct, 8) AS product_contribution_pct,
    ROUND(cumulative_revenue_pct, 8) AS cumulative_revenue_pct,
    CASE
        WHEN gross_sales = 0 THEN 'Cancellation Only'
        WHEN cumulative_revenue_pct <= 0.80 THEN 'Top 80% Core'
        WHEN cumulative_revenue_pct <= 0.95 THEN 'Next 15% Mid'
        ELSE 'Bottom 5% Long Tail'
    END AS pareto_tier
FROM ranked
ORDER BY revenue_rank;
