"""Data quality & reconciliation tests for Phase 03 analytical marts, KPIs, and Tableau exports."""

import csv

import duckdb

from behind_the_sales.config import get_project_root, load_project_config
from behind_the_sales.ingestion.build_marts import EXPORT_TABLES


def _connect() -> duckdb.DuckDBPyConnection:
    root = get_project_root()
    db_path = root / load_project_config()["paths"]["database_file"]
    return duckdb.connect(str(db_path), read_only=True)


def test_cross_mart_reconciliation_bridge_matches_exactly() -> None:
    con = _connect()
    try:
        rows = con.execute(
            "SELECT source_layer, gross_sales, cancellation_value, net_sales_proxy "
            "FROM metrics.kpi_reconciliation_bridge"
        ).fetchall()
    finally:
        con.close()

    assert len(rows) == 5
    base_gross, base_cancel, base_net = rows[0][1], rows[0][2], rows[0][3]
    assert float(base_gross) > 0
    assert float(base_cancel) > 0
    assert base_net == base_gross - base_cancel

    for layer, gross, cancel, net in rows[1:]:
        assert gross == base_gross, f"Gross Sales mismatch in {layer}"
        assert cancel == base_cancel, f"Cancellation Value mismatch in {layer}"
        assert net == base_net, f"Net Sales Proxy mismatch in {layer}"


def test_percentage_shares_sum_to_one() -> None:
    con = _connect()
    try:
        prod_share = con.execute(
            "SELECT SUM(product_contribution_pct) FROM marts.mart_product_performance"
        ).fetchone()[0]
        geo_share = con.execute(
            "SELECT SUM(country_revenue_share) FROM marts.mart_geography"
        ).fetchone()[0]
    finally:
        con.close()

    assert abs(float(prod_share) - 1.0) < 1e-5
    assert abs(float(geo_share) - 1.0) < 1e-5


def test_cohort_retention_bounds_and_month_zero_is_one() -> None:
    con = _connect()
    try:
        bad_m0 = con.execute(
            "SELECT COUNT(*) FROM marts.mart_cohort_retention "
            "WHERE tenure_month = 0 AND ABS(retention_rate - 1.0) > 1e-6"
        ).fetchone()[0]
        out_of_bounds = con.execute(
            "SELECT COUNT(*) FROM marts.mart_cohort_retention "
            "WHERE retention_rate < 0 OR retention_rate > 1.0"
        ).fetchone()[0]
    finally:
        con.close()

    assert bad_m0 == 0
    assert out_of_bounds == 0


def test_basket_metrics_are_valid_and_bounded() -> None:
    con = _connect()
    try:
        total, invalid = con.execute(
            """
            SELECT
                COUNT(*),
                SUM(
                    CASE
                        WHEN support <= 0 OR support > 1
                          OR confidence_a_to_b <= 0 OR confidence_a_to_b > 1
                          OR confidence_b_to_a <= 0 OR confidence_b_to_a > 1
                          OR lift <= 0
                          OR stock_code_a >= stock_code_b
                        THEN 1 ELSE 0
                    END
                )
            FROM marts.mart_product_basket
            """
        ).fetchone()
    finally:
        con.close()

    assert total > 0
    assert invalid == 0


def test_tableau_csv_exports_exist_and_match_duckdb_row_counts() -> None:
    root = get_project_root()
    export_dir = root / load_project_config()["paths"]["data_processed"] / "tableau_exports"
    con = _connect()
    try:
        for schema, name in EXPORT_TABLES:
            expected_rows = con.execute(f"SELECT COUNT(*) FROM {schema}.{name}").fetchone()[0]
            csv_path = export_dir / f"{name}.csv"
            pq_path = export_dir / f"{name}.parquet"
            assert csv_path.is_file(), f"Missing Tableau CSV export: {csv_path}"
            assert pq_path.is_file(), f"Missing Tableau Parquet export: {pq_path}"

            with csv_path.open("r", encoding="utf-8", newline="") as handle:
                actual_rows = sum(1 for _ in csv.reader(handle)) - 1
            assert actual_rows == expected_rows, f"Row mismatch in {csv_path.name}"
    finally:
        con.close()
