-- Phase 02: Country dimension (grain: 1 row per distinct country label)

CREATE OR REPLACE TABLE core.dim_country AS
WITH distinct_countries AS (
    SELECT DISTINCT country
    FROM staging.stg_retail_lines
    WHERE NOT is_cross_sheet_overlap
      AND NOT is_within_sheet_duplicate
)
SELECT
    country,
    CASE
        WHEN country = 'EIRE' THEN 'Ireland'
        ELSE country
    END AS country_display,
    CASE
        WHEN country = 'United Kingdom' THEN 'United Kingdom'
        ELSE 'International'
    END AS market_group,
    (country IN ('Unspecified', 'European Community')) AS is_ambiguous_label
FROM distinct_countries
ORDER BY country;
