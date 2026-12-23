-- Phase 02: Core invoice-line fact table
-- Grain: 1 row per deduplicated invoice line (cross-sheet overlap & exact within-sheet dupes removed).

CREATE OR REPLACE TABLE core.fact_sales_lines AS
SELECT
    ROW_NUMBER() OVER (ORDER BY source_sheet, source_row_number) AS line_id,
    CAST(strftime(invoice_date, '%Y%m%d') AS INTEGER) AS date_key,
    invoice_no,
    invoice_ts,
    invoice_date,
    stock_code_norm,
    customer_id,
    country,
    quantity,
    unit_price,
    line_amount,
    record_category,
    is_cancellation,
    is_non_product_code,
    is_identified_customer,
    source_sheet,
    source_row_number
FROM staging.stg_retail_lines
WHERE NOT is_cross_sheet_overlap
  AND NOT is_within_sheet_duplicate;
