-- Phase 01D: Load raw online retail invoice lines verbatim from staged Parquet files.
-- Expects placeholder {parquet_glob} to be substituted by the ingestion runner.

CREATE OR REPLACE TABLE raw.online_retail_lines AS
SELECT
    CAST(invoice AS VARCHAR) AS invoice,
    CAST(stock_code AS VARCHAR) AS stock_code,
    CAST(description AS VARCHAR) AS description,
    CAST(quantity AS BIGINT) AS quantity,
    CAST(invoice_date AS TIMESTAMP) AS invoice_date,
    CAST(price AS DOUBLE) AS price,
    CAST(customer_id AS VARCHAR) AS customer_id,
    CAST(country AS VARCHAR) AS country,
    CAST(source_file AS VARCHAR) AS source_file,
    CAST(source_sheet AS VARCHAR) AS source_sheet,
    CAST(source_row_number AS BIGINT) AS source_row_number,
    CAST(ingested_at_utc AS TIMESTAMPTZ) AS ingested_at_utc
FROM read_parquet('{parquet_glob}');
