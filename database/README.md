# Local DuckDB Database

This directory stores the local DuckDB analytical database file (`behind_the_sales.duckdb`) generated during pipeline execution.

- Database files (`*.duckdb`, `*.duckdb.wal`) are excluded from Git via `.gitignore`.
- All schemas, tables, and views are reproducibly built from the SQL scripts in `sql/` and ingestion utilities in `src/behind_the_sales/`.
