"""Data quality and row-count reconciliation tests on raw.online_retail_lines."""

import json

import duckdb

from behind_the_sales.config import get_project_root, load_dataset_config, load_project_config


def test_duckdb_raw_table_reconciles_to_source_audit() -> None:
    root = get_project_root()
    db_path = root / load_project_config()["paths"]["database_file"]
    audit_path = root / load_dataset_config()["dataset"]["metadata_dir"] / "source_audit.json"

    assert db_path.is_file(), "DuckDB database must exist after Task 01D"
    audit = json.loads(audit_path.read_text(encoding="utf-8"))
    expected_total = audit["workbook"]["total_row_count"]
    expected_by_sheet = {s["sheet_name"]: s["row_count"] for s in audit["sheets"]}

    con = duckdb.connect(str(db_path), read_only=True)
    try:
        actual_total = con.execute("SELECT COUNT(*) FROM raw.online_retail_lines").fetchone()[0]
        actual_by_sheet = dict(
            con.execute(
                "SELECT source_sheet, COUNT(*) FROM raw.online_retail_lines GROUP BY 1"
            ).fetchall()
        )
        col_types = {
            r[0]: r[1] for r in con.execute("DESCRIBE raw.online_retail_lines").fetchall()
        }
        non_null_check = con.execute(
            """
            SELECT
                COUNT(*) - COUNT(invoice) AS null_invoice,
                COUNT(*) - COUNT(stock_code) AS null_stock_code,
                COUNT(*) - COUNT(quantity) AS null_quantity,
                COUNT(*) - COUNT(invoice_date) AS null_invoice_date,
                COUNT(*) - COUNT(price) AS null_price,
                COUNT(*) - COUNT(country) AS null_country
            FROM raw.online_retail_lines
            """
        ).fetchone()
    finally:
        con.close()

    assert actual_total == expected_total == 1_067_371
    assert actual_by_sheet == expected_by_sheet
    assert col_types["invoice"] == "VARCHAR"
    assert col_types["stock_code"] == "VARCHAR"
    assert col_types["customer_id"] == "VARCHAR"
    assert non_null_check == (0, 0, 0, 0, 0, 0)
