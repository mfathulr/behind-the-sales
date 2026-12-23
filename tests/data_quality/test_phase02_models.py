"""Data quality, uniqueness, referential integrity, and reconciliation tests for Phase 02."""

import duckdb

from behind_the_sales.config import get_project_root, load_project_config


def _connect() -> duckdb.DuckDBPyConnection:
    root = get_project_root()
    db_path = root / load_project_config()["paths"]["database_file"]
    return duckdb.connect(str(db_path), read_only=True)


def test_raw_to_staging_to_fact_row_reconciliation() -> None:
    con = _connect()
    try:
        raw_cnt = con.execute("SELECT COUNT(*) FROM raw.online_retail_lines").fetchone()[0]
        stg_cnt, overlap_cnt, within_dup_cnt = con.execute(
            """
            SELECT
                COUNT(*),
                SUM(CASE WHEN is_cross_sheet_overlap THEN 1 ELSE 0 END),
                SUM(CASE WHEN NOT is_cross_sheet_overlap AND is_within_sheet_duplicate
                         THEN 1 ELSE 0 END)
            FROM staging.stg_retail_lines
            """
        ).fetchone()
        fact_cnt = con.execute("SELECT COUNT(*) FROM core.fact_sales_lines").fetchone()[0]
    finally:
        con.close()

    assert raw_cnt == stg_cnt == 1_067_371
    assert overlap_cnt == 22_523
    assert fact_cnt == stg_cnt - overlap_cnt - within_dup_cnt


def test_fact_table_has_no_null_categories_and_exact_arithmetic() -> None:
    con = _connect()
    try:
        null_cat, bad_math, overlap_left = con.execute(
            """
            SELECT
                SUM(CASE WHEN record_category IS NULL THEN 1 ELSE 0 END),
                SUM(CASE WHEN line_amount <> CAST(quantity AS DECIMAL(18, 4)) * unit_price
                         THEN 1 ELSE 0 END),
                SUM(CASE WHEN source_sheet = 'Year 2009-2010'
                          AND invoice_ts >= TIMESTAMP '2010-12-01 00:00:00'
                         THEN 1 ELSE 0 END)
            FROM core.fact_sales_lines
            """
        ).fetchone()
    finally:
        con.close()

    assert null_cat == 0
    assert bad_math == 0
    assert overlap_left == 0


def test_dimension_and_fact_primary_keys_are_unique_and_non_null() -> None:
    checks = [
        ("core.dim_date", "date_key"),
        ("core.dim_product", "stock_code_norm"),
        ("core.dim_customer", "customer_id"),
        ("core.dim_country", "country"),
        ("core.fact_sales_lines", "line_id"),
    ]
    con = _connect()
    try:
        for table, pk in checks:
            total, distinct_cnt, null_cnt = con.execute(
                f"""
                SELECT
                    COUNT(*),
                    COUNT(DISTINCT {pk}),
                    COUNT(*) - COUNT({pk})
                FROM {table}
                """
            ).fetchone()
            assert total > 0, f"{table} should not be empty"
            assert null_cnt == 0, f"{table}.{pk} contains NULLs"
            assert total == distinct_cnt, f"{table}.{pk} is not unique"
    finally:
        con.close()


def test_fact_referential_integrity_against_all_dimensions() -> None:
    con = _connect()
    try:
        orphan_dates = con.execute(
            """
            SELECT COUNT(*)
            FROM core.fact_sales_lines f
            LEFT JOIN core.dim_date d ON f.date_key = d.date_key
            WHERE d.date_key IS NULL
            """
        ).fetchone()[0]
        orphan_products = con.execute(
            """
            SELECT COUNT(*)
            FROM core.fact_sales_lines f
            LEFT JOIN core.dim_product p ON f.stock_code_norm = p.stock_code_norm
            WHERE p.stock_code_norm IS NULL
            """
        ).fetchone()[0]
        orphan_customers = con.execute(
            """
            SELECT COUNT(*)
            FROM core.fact_sales_lines f
            LEFT JOIN core.dim_customer c ON f.customer_id = c.customer_id
            WHERE f.customer_id IS NOT NULL AND c.customer_id IS NULL
            """
        ).fetchone()[0]
        orphan_countries = con.execute(
            """
            SELECT COUNT(*)
            FROM core.fact_sales_lines f
            LEFT JOIN core.dim_country c ON f.country = c.country
            WHERE c.country IS NULL
            """
        ).fetchone()[0]
    finally:
        con.close()

    assert orphan_dates == 0
    assert orphan_products == 0
    assert orphan_customers == 0
    assert orphan_countries == 0
