-- Phase 03: Cross-Mart Reconciliation Bridge View
-- Verifies exact GBP agreement across fact_sales_lines, marts, and executive KPIs.

CREATE OR REPLACE VIEW metrics.kpi_reconciliation_bridge AS
SELECT
    'core.fact_sales_lines' AS source_layer,
    CAST(
        SUM(CASE WHEN record_category = 'eligible_sale' THEN line_amount ELSE 0 END)
        AS DECIMAL(18, 2)
    ) AS gross_sales,
    CAST(
        SUM(CASE WHEN record_category = 'cancellation' THEN ABS(line_amount) ELSE 0 END)
        AS DECIMAL(18, 2)
    ) AS cancellation_value,
    CAST(
        SUM(CASE WHEN record_category = 'eligible_sale' THEN line_amount ELSE 0 END)
        - SUM(CASE WHEN record_category = 'cancellation' THEN ABS(line_amount) ELSE 0 END)
        AS DECIMAL(18, 2)
    ) AS net_sales_proxy
FROM core.fact_sales_lines
UNION ALL
SELECT
    'marts.mart_sales_monthly' AS source_layer,
    CAST(SUM(gross_sales) AS DECIMAL(18, 2)),
    CAST(SUM(cancellation_value) AS DECIMAL(18, 2)),
    CAST(SUM(net_sales_proxy) AS DECIMAL(18, 2))
FROM marts.mart_sales_monthly
UNION ALL
SELECT
    'marts.mart_product_performance' AS source_layer,
    CAST(SUM(gross_sales) AS DECIMAL(18, 2)),
    CAST(SUM(cancellation_value) AS DECIMAL(18, 2)),
    CAST(SUM(net_sales_proxy) AS DECIMAL(18, 2))
FROM marts.mart_product_performance
UNION ALL
SELECT
    'marts.mart_geography' AS source_layer,
    CAST(SUM(gross_sales) AS DECIMAL(18, 2)),
    CAST(SUM(cancellation_value) AS DECIMAL(18, 2)),
    CAST(SUM(net_sales_proxy) AS DECIMAL(18, 2))
FROM marts.mart_geography
UNION ALL
SELECT
    'metrics.kpi_executive_summary' AS source_layer,
    gross_sales,
    cancellation_value,
    net_sales_proxy
FROM metrics.kpi_executive_summary;
