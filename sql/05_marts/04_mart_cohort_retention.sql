-- Phase 03: Monthly acquisition cohort retention mart (BR-004)
-- Grain: 1 row per cohort_month x tenure_month (Layer 4 identified customers)

CREATE OR REPLACE TABLE marts.mart_cohort_retention AS
WITH cust_months AS (
    SELECT DISTINCT
        f.customer_id,
        c.cohort_month,
        c.is_left_censored_cohort,
        d.year_month AS activity_month,
        d.is_partial_month AS is_partial_activity_month,
        DATE_DIFF(
            'month',
            CAST(c.cohort_month || '-01' AS DATE),
            CAST(d.year_month || '-01' AS DATE)
        ) AS tenure_month
    FROM core.fact_sales_lines f
    INNER JOIN core.dim_customer c ON f.customer_id = c.customer_id
    INNER JOIN core.dim_date d ON f.date_key = d.date_key
    WHERE f.record_category = 'eligible_sale'
      AND f.is_identified_customer
      AND c.cohort_month IS NOT NULL
),
cohort_sizes AS (
    SELECT
        cohort_month,
        COUNT(DISTINCT customer_id) AS cohort_size
    FROM cust_months
    WHERE tenure_month = 0
    GROUP BY cohort_month
),
cohort_sales AS (
    SELECT
        c.cohort_month,
        d.year_month AS activity_month,
        CAST(SUM(f.line_amount) AS DECIMAL(18, 2)) AS cohort_gross_sales
    FROM core.fact_sales_lines f
    INNER JOIN core.dim_customer c ON f.customer_id = c.customer_id
    INNER JOIN core.dim_date d ON f.date_key = d.date_key
    WHERE f.record_category = 'eligible_sale'
      AND f.is_identified_customer
      AND c.cohort_month IS NOT NULL
    GROUP BY c.cohort_month, d.year_month
),
retention_agg AS (
    SELECT
        m.cohort_month,
        BOOL_OR(m.is_left_censored_cohort) AS is_left_censored_cohort,
        m.tenure_month,
        m.activity_month,
        BOOL_OR(m.is_partial_activity_month) AS is_partial_activity_month,
        COUNT(DISTINCT m.customer_id) AS active_customers
    FROM cust_months m
    WHERE m.tenure_month >= 0
    GROUP BY m.cohort_month, m.tenure_month, m.activity_month
)
SELECT
    r.cohort_month,
    r.is_left_censored_cohort,
    r.tenure_month,
    r.activity_month,
    r.is_partial_activity_month,
    s.cohort_size,
    r.active_customers,
    ROUND(CAST(r.active_customers AS DOUBLE) / NULLIF(s.cohort_size, 0), 6) AS retention_rate,
    COALESCE(cs.cohort_gross_sales, 0) AS cohort_gross_sales
FROM retention_agg r
INNER JOIN cohort_sizes s ON r.cohort_month = s.cohort_month
LEFT JOIN cohort_sales cs
    ON r.cohort_month = cs.cohort_month
   AND r.activity_month = cs.activity_month
ORDER BY r.cohort_month, r.tenure_month;
