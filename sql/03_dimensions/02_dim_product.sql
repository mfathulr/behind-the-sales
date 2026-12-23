-- Phase 02: Product dimension (grain: 1 row per normalized stock_code_norm)
-- Resolves multi-description SKUs deterministically by frequency, then latest timestamp.

CREATE OR REPLACE TABLE core.dim_product AS
WITH active_lines AS (
    SELECT *
    FROM staging.stg_retail_lines
    WHERE NOT is_cross_sheet_overlap
      AND NOT is_within_sheet_duplicate
),
desc_freq AS (
    SELECT
        stock_code_norm,
        description_clean,
        COUNT(*) AS freq,
        MAX(invoice_ts) AS last_used_ts
    FROM active_lines
    WHERE description_clean IS NOT NULL
    GROUP BY stock_code_norm, description_clean
),
canonical_desc AS (
    SELECT
        stock_code_norm,
        description_clean AS canonical_description,
        ROW_NUMBER() OVER (
            PARTITION BY stock_code_norm
            ORDER BY freq DESC, last_used_ts DESC, description_clean ASC
        ) AS rn
    FROM desc_freq
),
sku_summary AS (
    SELECT
        stock_code_norm,
        BOOL_OR(is_non_product_code) AS is_non_product_code,
        COUNT(DISTINCT description_clean) AS distinct_description_count,
        MIN(invoice_date) AS first_seen_date,
        MAX(invoice_date) AS last_seen_date
    FROM active_lines
    GROUP BY stock_code_norm
)
SELECT
    s.stock_code_norm,
    COALESCE(c.canonical_description, 'UNKNOWN DESCRIPTION') AS canonical_description,
    CASE
        WHEN LENGTH(COALESCE(c.canonical_description, 'UNKNOWN DESCRIPTION')) > 28
            THEN LEFT(COALESCE(c.canonical_description, 'UNKNOWN DESCRIPTION'), 25) || '...'
        ELSE COALESCE(c.canonical_description, 'UNKNOWN DESCRIPTION')
    END AS short_label,
    s.distinct_description_count,
    s.is_non_product_code,
    s.first_seen_date,
    s.last_seen_date
FROM sku_summary s
LEFT JOIN canonical_desc c
    ON s.stock_code_norm = c.stock_code_norm
   AND c.rn = 1
ORDER BY s.stock_code_norm;
