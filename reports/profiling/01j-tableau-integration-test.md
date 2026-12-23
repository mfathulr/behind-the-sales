# Task 01J — Tableau–DuckDB Integration Test Report

## 1. Test Metadata

| Attribute | Value |
|---|---|
| **Test Date (UTC)** | `2026-12-23` |
| **Operating System** | Microsoft Windows 11 Home Single Language (`10.0.26300`, 64-bit) |
| **DuckDB Version** | `2.0.1` (Python embedded package; no standalone CLI) |
| **Target Database** | `database/behind_the_sales.duckdb` |
| **Related ADR** | `docs/decisions/ADR-004-tableau-connectivity-and-fallback-strategy.md` |

---

## 2. Empirical Environment Inspection Results

| Component Checked | Inspection Method | Actual Finding |
|---|---|---|
| **Tableau Desktop installation** | `Get-ChildItem "C:\Program Files\Tableau"` | **Not found** on local machine |
| **My Tableau Repository** | `Get-ChildItem "$env:USERPROFILE\Documents\My Tableau Repository"` | **Not found** on local machine |
| **DuckDB ODBC driver** | `Get-OdbcDriver \| Where-Object { $_.Name -match 'DuckDB' }` | **Not installed** |
| **Java runtime / JDBC drivers** | `Get-Command java` & `C:\Program Files\Tableau\Drivers` | **Not installed** |

---

## 3. Integration Decision (ADR-004 Outcome)

- **Direct Tableau–DuckDB live connection:** **Not currently available** in this local Windows environment (neither Tableau Desktop nor DuckDB ODBC/JDBC drivers are installed locally).
- **Approved Architecture Path (Fallback Activated):**
  1. **DuckDB remains the sole analytical database and SQL source of truth** (`sql/00_database_setup/` through `sql/06_metrics/`).
  2. In **Phase 03**, add a deterministic Python export step (`src/behind_the_sales/ingestion/export_marts.py`) that exports all validated `marts.*` and `metrics.*` tables from `database/behind_the_sales.duckdb` to Tableau-compatible **CSV and Parquet** files in `data/processed/tableau_exports/`, accompanied by automated row-count and KPI total reconciliation tests.
  3. This ensures seamless compatibility whether dashboards are built in **Tableau Desktop** or **Tableau Public** (which natively supports CSV/text extracts without requiring paid JDBC/ODBC connector setup).
