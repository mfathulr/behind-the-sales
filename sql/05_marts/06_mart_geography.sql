-- Phase 03: Geographic performance mart (BR-006)
-- Grain: 1 row per country

CREATE OR REPLACE TABLE marts.mart_geography AS
WITH geo_agg AS (
    SELECT
        f.country,
        c.country_display,
        c.market_group,
        c.is_ambiguous_label,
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
        SUM(CASE WHEN f.record_category = 'eligible_sale' THEN f.quantity ELSE 0 END)
            AS units_sold,
        COUNT(
            DISTINCT CASE
                WHEN f.record_category = 'eligible_sale' AND f.is_identified_customer
                    THEN f.customer_id
            END
        ) AS active_customers
    FROM core.fact_sales_lines f
    INNER JOIN core.dim_country c ON f.country = c.country
    WHERE f.record_category IN ('eligible_sale', 'cancellation')
    GROUP BY f.country, c.country_display, c.market_group, c.is_ambiguous_label
)
SELECT
    country,
    country_display,
    market_group,
    is_ambiguous_label,
    gross_sales,
    cancellation_value,
    CAST(gross_sales - cancellation_value AS DECIMAL(18, 2)) AS net_sales_proxy,
    ROUND(
        CAST(cancellation_value AS DOUBLE) / NULLIF(CAST(gross_sales AS DOUBLE), 0), 6
    ) AS cancellation_rate,
    ROUND(
        CAST(gross_sales AS DOUBLE) / NULLIF(SUM(CAST(gross_sales AS DOUBLE)) OVER (), 0), 8
    ) AS country_revenue_share,
    orders,
    units_sold,
    active_customers,
    ROUND(CAST(gross_sales AS DOUBLE) / NULLIF(orders, 0), 2) AS aov
FROM geo_agg
ORDER BY gross_sales DESC;
