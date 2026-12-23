# Phase 03 — Analytical Marts & KPI Reconciliation Report

- **Generated at (UTC):** `2026-12-23T08:52:45+00:00`

## 1. Governed Executive KPI Scorecard (`metrics.kpi_executive_summary`)

| KPI | Value |
|---|---:|
| Gross Sales (`KPI-001`) | £19,645,603.04 |
| Cancellation Value (`KPI-002`) | £716,495.53 |
| Net Sales Proxy (`KPI-003`) | £18,929,107.51 |
| Cancellation Rate (`KPI-004`) | 3.65% |
| Orders (`KPI-005`) | 39,516 |
| Cancellation Invoices | 7,406 |
| Units Sold (`KPI-006`) | 11,188,119 |
| Average Order Value / AOV (`KPI-007`) | £497.16 |
| Average Selling Price / ASP (`KPI-008`) | £1.7559 |
| Active Identified Customers (`KPI-009`) | 5,852 |
| Repeat Customers (≥ 2 Orders) | 4,234 |
| Repeat Customer Rate (`KPI-010`) | 72.35% |
| Unidentified Customer Gross Sales | £2,577,035.07 |
| Unidentified Sales Share | 13.12% |

## 2. Cross-Mart GBP Reconciliation Bridge (`metrics.kpi_reconciliation_bridge`)

| Source Layer | Gross Sales (GBP) | Cancellation Value (GBP) | Net Sales Proxy (GBP) |
|---|---:|---:|---:|
| `core.fact_sales_lines` | 19,645,603.04 | 716,495.53 | 18,929,107.51 |
| `marts.mart_sales_monthly` | 19,645,603.04 | 716,495.53 | 18,929,107.51 |
| `marts.mart_product_performance` | 19,645,603.04 | 716,495.53 | 18,929,107.51 |
| `marts.mart_geography` | 19,645,603.04 | 716,495.53 | 18,929,107.51 |
| `metrics.kpi_executive_summary` | 19,645,603.04 | 716,495.53 | 18,929,107.51 |

## 3. Tableau Governed Mart Exports (`data/processed/tableau_exports/`, ADR-004)

| Table / View | Rows | CSV Export | Parquet Export |
|---|---:|---|---|
| `marts.mart_sales_monthly` | 25 | `mart_sales_monthly.csv` | `mart_sales_monthly.parquet` |
| `marts.mart_product_performance` | 4,744 | `mart_product_performance.csv` | `mart_product_performance.parquet` |
| `marts.mart_customer_summary` | 5,852 | `mart_customer_summary.csv` | `mart_customer_summary.parquet` |
| `marts.mart_cohort_retention` | 325 | `mart_cohort_retention.csv` | `mart_cohort_retention.parquet` |
| `marts.mart_product_basket` | 600,668 | `mart_product_basket.csv` | `mart_product_basket.parquet` |
| `marts.mart_geography` | 43 | `mart_geography.csv` | `mart_geography.parquet` |
| `marts.mart_cancellations_invoices` | 7,406 | `mart_cancellations_invoices.csv` | `mart_cancellations_invoices.parquet` |
| `metrics.kpi_executive_summary` | 1 | `kpi_executive_summary.csv` | `kpi_executive_summary.parquet` |
| `metrics.kpi_reconciliation_bridge` | 5 | `kpi_reconciliation_bridge.csv` | `kpi_reconciliation_bridge.parquet` |
