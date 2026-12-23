-- Phase 02: Customer dimension (grain: 1 row per identified customer_id)
-- Unidentified transactions (customer_id IS NULL) remain in fact_sales_lines with NULL FK.

CREATE OR REPLACE TABLE core.dim_customer AS
WITH identified_lines AS (
    SELECT *
    FROM staging.stg_retail_lines
    WHERE NOT is_cross_sheet_overlap
      AND NOT is_within_sheet_duplicate
      AND is_identified_customer
),
country_rank AS (
    SELECT
        customer_id,
        country,
        COUNT(*) AS line_cnt,
        MAX(invoice_ts) AS last_ts,
        ROW_NUMBER() OVER (
            PARTITION BY customer_id
            ORDER BY COUNT(*) DESC, MAX(invoice_ts) DESC, country ASC
        ) AS rn
    FROM identified_lines
    GROUP BY customer_id, country
),
customer_agg AS (
    SELECT
        customer_id,
        MIN(invoice_date) AS first_activity_date,
        MAX(invoice_date) AS last_activity_date,
        MIN(CASE WHEN record_category = 'eligible_sale' THEN invoice_date END)
            AS first_eligible_purchase_date,
        MAX(CASE WHEN record_category = 'eligible_sale' THEN invoice_date END)
            AS last_eligible_purchase_date
    FROM identified_lines
    GROUP BY customer_id
)
SELECT
    a.customer_id,
    c.country AS primary_country,
    a.first_activity_date,
    a.last_activity_date,
    a.first_eligible_purchase_date,
    a.last_eligible_purchase_date,
    strftime(a.first_eligible_purchase_date, '%Y-%m') AS cohort_month,
    (strftime(a.first_eligible_purchase_date, '%Y-%m') = '2009-12') AS is_left_censored_cohort
FROM customer_agg a
LEFT JOIN country_rank c
    ON a.customer_id = c.customer_id
   AND c.rn = 1
ORDER BY a.customer_id;
