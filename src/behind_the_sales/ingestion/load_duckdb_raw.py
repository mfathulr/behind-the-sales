"""Initialize DuckDB schemas and load raw.online_retail_lines from staged Parquet."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import duckdb

from behind_the_sales.config import get_project_root, load_dataset_config, load_project_config


def load_raw_to_duckdb(
    db_path: Path,
    parquet_dir: Path,
    sql_root: Path,
) -> dict[str, Any]:
    """Create DuckDB schemas and load all staged Parquet files into raw.online_retail_lines."""
    parquet_files = sorted(parquet_dir.glob("online_retail_*.parquet"))
    if not parquet_files:
        raise FileNotFoundError(f"No staged Parquet files found in {parquet_dir}")

    db_path.parent.mkdir(parents=True, exist_ok=True)
    schema_sql = (sql_root / "00_database_setup" / "01_create_schemas.sql").read_text(
        encoding="utf-8"
    )
    raw_sql_template = (sql_root / "01_raw" / "01_load_raw_online_retail.sql").read_text(
        encoding="utf-8"
    )
    parquet_glob = (parquet_dir / "online_retail_*.parquet").as_posix()
    raw_sql = raw_sql_template.replace("{parquet_glob}", parquet_glob)

    con = duckdb.connect(str(db_path))
    try:
        con.execute(schema_sql)
        con.execute(raw_sql)
        total_rows = con.execute("SELECT COUNT(*) FROM raw.online_retail_lines").fetchone()[0]
        by_sheet = con.execute(
            """
            SELECT source_sheet, COUNT(*) AS row_count
            FROM raw.online_retail_lines
            GROUP BY source_sheet
            ORDER BY source_sheet
            """
        ).fetchall()
    finally:
        con.close()

    return {
        "database_path": str(db_path),
        "parquet_files_loaded": [p.name for p in parquet_files],
        "total_rows_loaded": int(total_rows),
        "rows_by_sheet": {sheet: int(cnt) for sheet, cnt in by_sheet},
    }


def run_duckdb_raw_load() -> dict[str, Any]:
    """Run DuckDB raw load using paths from config/project.yaml and config/dataset.yaml."""
    root = get_project_root()
    proj_cfg = load_project_config()["paths"]
    dataset_cfg = load_dataset_config()["dataset"]

    db_path = root / proj_cfg["database_file"]
    parquet_dir = root / dataset_cfg["staging_dir"]
    sql_root = root / proj_cfg["sql_dir"]
    return load_raw_to_duckdb(db_path, parquet_dir, sql_root)


if __name__ == "__main__":
    result = run_duckdb_raw_load()
    print(f"DuckDB database: {result['database_path']}")
    print(f"Total rows loaded into raw.online_retail_lines: {result['total_rows_loaded']:,}")
    for sheet, count in result["rows_by_sheet"].items():
        print(f"  - {sheet}: {count:,}")
