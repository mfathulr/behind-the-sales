-- Phase 03: Identified customer summary, concentration & RFM segmentation mart (BR-003, BR-004)
-- Grain: 1 row per identified customer_id with >= 1 eligible_sale (Layer 4)

CREATE OR REPLACE TABLE marts.mart_customer_summary AS
WITH snapshot AS (
    SELECT MAX(invoice_date) AS snapshot_date
    FROM core.fact_sales_lines
    WHERE record_category = 'eligible_sale'
),
cust_agg AS (
    SELECT
        f.customer_id,
        c.primary_country,
        c.cohort_month,
        c.is_left_censored_cohort,
        MIN(CASE WHEN f.record_category = 'eligible_sale' THEN f.invoice_date END)
            AS first_purchase_date,
        MAX(CASE WHEN f.record_category = 'eligible_sale' THEN f.invoice_date END)
            AS last_purchase_date,
        COUNT(DISTINCT CASE WHEN f.record_category = 'eligible_sale' THEN f.invoice_no END)
            AS order_count,
        SUM(CASE WHEN f.record_category = 'eligible_sale' THEN f.quantity ELSE 0 END)
            AS units_sold,
        CAST(
            SUM(CASE WHEN f.record_category = 'eligible_sale' THEN f.line_amount ELSE 0 END)
            AS DECIMAL(18, 2)
        ) AS gross_sales,
        CAST(
            SUM(CASE WHEN f.record_category = 'cancellation' THEN ABS(f.line_amount) ELSE 0 END)
            AS DECIMAL(18, 2)
        ) AS cancellation_value
    FROM core.fact_sales_lines f
    INNER JOIN core.dim_customer c ON f.customer_id = c.customer_id
    WHERE f.record_category IN ('eligible_sale', 'cancellation')
      AND f.is_identified_customer
    GROUP BY f.customer_id, c.primary_country, c.cohort_month, c.is_left_censored_cohort
    HAVING COUNT(DISTINCT CASE WHEN f.record_category = 'eligible_sale' THEN f.invoice_no END) >= 1
),
scored AS (
    SELECT
        a.*,
        DATE_DIFF('day', a.last_purchase_date, s.snapshot_date) AS recency_days,
        (a.order_count >= 2) AS is_repeat_customer,
        CAST(a.gross_sales - a.cancellation_value AS DECIMAL(18, 2)) AS net_sales_proxy,
        ROUND(CAST(a.gross_sales AS DOUBLE) / NULLIF(a.order_count, 0), 2) AS aov,
        NTILE(5) OVER (ORDER BY DATE_DIFF('day', a.last_purchase_date, s.snapshot_date) DESC)
            AS r_score,
        NTILE(5) OVER (ORDER BY a.order_count ASC, a.gross_sales ASC) AS f_score,
        NTILE(5) OVER (ORDER BY a.gross_sales ASC, a.order_count ASC) AS m_score,
        ROW_NUMBER() OVER (ORDER BY a.gross_sales DESC, a.customer_id ASC) AS revenue_rank,
        SUM(CAST(a.gross_sales AS DOUBLE)) OVER (
            ORDER BY a.gross_sales DESC, a.customer_id ASC
            ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
        ) / NULLIF(SUM(CAST(a.gross_sales AS DOUBLE)) OVER (), 0)
            AS cumulative_customer_revenue_pct
    FROM cust_agg a
    CROSS JOIN snapshot s
)
SELECT
    customer_id,
    primary_country,
    cohort_month,
    is_left_censored_cohort,
    first_purchase_date,
    last_purchase_date,
    recency_days,
    order_count,
    is_repeat_customer,
    units_sold,
    gross_sales,
    cancellation_value,
    net_sales_proxy,
    aov,
    r_score,
    f_score,
    m_score,
    (r_score * 100 + f_score * 10 + m_score) AS rfm_code,
    CASE
        WHEN r_score >= 4 AND f_score >= 4 AND m_score >= 4 THEN 'Champions'
        WHEN r_score >= 3 AND f_score >= 3 THEN 'Loyal Customers'
        WHEN r_score >= 4 AND f_score <= 2 THEN 'Recent / Potential Loyalists'
        WHEN r_score <= 2 AND f_score >= 3 THEN 'At Risk'
        WHEN r_score <= 2 AND f_score <= 2 THEN 'Hibernating / Lost'
        ELSE 'Needs Attention'
    END AS rfm_segment,
    revenue_rank,
    ROUND(cumulative_customer_revenue_pct, 8) AS cumulative_customer_revenue_pct
FROM scored
ORDER BY revenue_rank;
