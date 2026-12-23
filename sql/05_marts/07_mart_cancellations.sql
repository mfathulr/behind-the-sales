-- Phase 03: Cancellation investigation mart (BR-007)
-- Grain: 1 row per cancellation invoice (for outlier & concentration analysis)

CREATE OR REPLACE TABLE marts.mart_cancellations_invoices AS
SELECT
    f.invoice_no,
    MIN(d.year_month) AS year_month,
    MIN(f.invoice_date) AS invoice_date,
    ANY_VALUE(f.country) AS country,
    ANY_VALUE(f.customer_id) AS customer_id,
    BOOL_OR(f.is_identified_customer) AS is_identified_customer,
    COUNT(*) AS cancelled_lines,
    SUM(ABS(f.quantity)) AS cancelled_units,
    CAST(SUM(ABS(f.line_amount)) AS DECIMAL(18, 2)) AS cancellation_value
FROM core.fact_sales_lines f
INNER JOIN core.dim_date d ON f.date_key = d.date_key
WHERE f.record_category = 'cancellation'
GROUP BY f.invoice_no
ORDER BY cancellation_value DESC;
