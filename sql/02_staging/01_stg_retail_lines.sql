-- Phase 02: Staging model — standardized types, audit flags, and mutually exclusive categories.
-- Preserves 100% of rows from raw.online_retail_lines (1:1 reconciliation).

CREATE OR REPLACE TABLE staging.stg_retail_lines AS
WITH base AS (
    SELECT
        TRIM(invoice) AS invoice_no,
        TRIM(stock_code) AS stock_code,
        UPPER(TRIM(stock_code)) AS stock_code_norm,
        description AS description_raw,
        NULLIF(TRIM(description), '') AS description_clean,
        quantity,
        invoice_date AS invoice_ts,
        CAST(invoice_date AS DATE) AS invoice_date,
        CAST(ROUND(price, 4) AS DECIMAL(18, 4)) AS unit_price,
        CAST(quantity AS DECIMAL(18, 4))
            * CAST(ROUND(price, 4) AS DECIMAL(18, 4)) AS line_amount,
        NULLIF(TRIM(customer_id), '') AS customer_id,
        TRIM(country) AS country,
        source_file,
        source_sheet,
        source_row_number,
        ingested_at_utc,
        (
            source_sheet = 'Year 2009-2010'
            AND invoice_date >= TIMESTAMP '2010-12-01 00:00:00'
        ) AS is_cross_sheet_overlap,
        (
            UPPER(TRIM(stock_code)) IN (
                'DOT',
                'POST',
                'M',
                'AMAZONFEE',
                'B',
                'BANK CHARGES',
                'D',
                'C2',
                'CRUK',
                'ADJUST',
                'ADJUST2',
                'S',
                'PADS',
                'SP1002'
            )
            OR UPPER(TRIM(stock_code)) LIKE 'TEST%'
        ) AS is_non_product_code,
        (NULLIF(TRIM(customer_id), '') IS NOT NULL) AS is_identified_customer
    FROM raw.online_retail_lines
),
ranked AS (
    SELECT
        *,
        ROW_NUMBER() OVER (
            PARTITION BY
                source_sheet,
                invoice_no,
                stock_code_norm,
                COALESCE(description_clean, ''),
                quantity,
                invoice_ts,
                unit_price,
                COALESCE(customer_id, ''),
                country
            ORDER BY source_row_number
        ) AS within_sheet_dup_rank
    FROM base
)
SELECT
    invoice_no,
    stock_code,
    stock_code_norm,
    description_raw,
    description_clean,
    quantity,
    invoice_ts,
    invoice_date,
    unit_price,
    line_amount,
    customer_id,
    country,
    source_file,
    source_sheet,
    source_row_number,
    ingested_at_utc,
    is_cross_sheet_overlap,
    (within_sheet_dup_rank > 1) AS is_within_sheet_duplicate,
    is_non_product_code,
    is_identified_customer,
    (
        NOT is_non_product_code
        AND UPPER(invoice_no) LIKE 'C%'
        AND quantity < 0
        AND unit_price > 0
    ) AS is_cancellation,
    CASE
        WHEN is_non_product_code THEN 'non_product_fee'
        WHEN UPPER(invoice_no) LIKE 'C%' AND quantity < 0 AND unit_price > 0 THEN 'cancellation'
        WHEN UPPER(invoice_no) LIKE 'C%' THEN 'cancellation_anomaly'
        WHEN unit_price < 0 THEN 'negative_price_adjustment'
        WHEN quantity < 0 AND unit_price = 0 THEN 'neg_qty_zero_price_adjustment'
        WHEN quantity > 0 AND unit_price = 0 THEN 'pos_qty_zero_price_adjustment'
        WHEN quantity > 0 AND unit_price > 0 THEN 'eligible_sale'
        ELSE 'other_anomaly'
    END AS record_category
FROM ranked;
