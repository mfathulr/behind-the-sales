-- Phase 02: Calendar date dimension (grain: 1 row per calendar date)

CREATE OR REPLACE TABLE core.dim_date AS
WITH bounds AS (
    SELECT
        MIN(invoice_date) AS min_date,
        MAX(invoice_date) AS max_date
    FROM staging.stg_retail_lines
    WHERE NOT is_cross_sheet_overlap
),
dates AS (
    SELECT CAST(d AS DATE) AS full_date
    FROM bounds,
         generate_series(bounds.min_date, bounds.max_date, INTERVAL 1 DAY) AS t(d)
)
SELECT
    CAST(strftime(full_date, '%Y%m%d') AS INTEGER) AS date_key,
    full_date,
    EXTRACT(YEAR FROM full_date)::INTEGER AS year,
    EXTRACT(QUARTER FROM full_date)::INTEGER AS quarter,
    EXTRACT(MONTH FROM full_date)::INTEGER AS month,
    strftime(full_date, '%B') AS month_name,
    strftime(full_date, '%Y-%m') AS year_month,
    EXTRACT(DAY FROM full_date)::INTEGER AS day_of_month,
    EXTRACT(ISODOW FROM full_date)::INTEGER AS day_of_week_iso,
    strftime(full_date, '%A') AS day_name,
    (EXTRACT(ISODOW FROM full_date) IN (6, 7)) AS is_weekend,
    (strftime(full_date, '%Y-%m') = '2011-12') AS is_partial_month
FROM dates
ORDER BY full_date;
