# Phase 02 — SQL Modeling & Row Reconciliation Report

- **Generated at (UTC):** `2026-12-23T08:48:52+00:00`

## 1. End-to-End Row Reconciliation (`raw` → `staging` → `core.fact_sales_lines`)

| Stage / Adjustment | Row Count | Notes |
|---|---:|---|
| `raw.online_retail_lines` | 1,067,371 | 100% verbatim load from both Excel sheets |
| `staging.stg_retail_lines` | 1,067,371 | 1:1 match with raw (adds flags & categories) |
| `(-) Cross-sheet overlap (2010-12-01..09)` | -22,523 | Removed from `Year 2009-2010` (`Year 2010-2011` authoritative) |
| `(-) Within-sheet exact duplicates` | -11,812 | Exact duplicates on non-overlap rows |
| **`core.fact_sales_lines`** | **1,033,036** | Deduplicated invoice-line fact table |

## 2. Dimension Table Counts (`core` Schema)

| Dimension Table | Primary Key | Row Count |
|---|---|---:|
| `core.dim_date` | `date_key` | 739 |
| `core.dim_product` | `stock_code_norm` | 5,131 |
| `core.dim_customer` | `customer_id` | 5,942 |
| `core.dim_country` | `country` | 43 |

## 3. `core.fact_sales_lines` Breakdown by `record_category`

| `record_category` | Rows | % of Fact | Distinct Invoices | Sum Line Amount (GBP) |
|---|---:|---:|---:|---:|
| `eligible_sale` | 1,003,415 | 97.13% | 39,516 | 19,645,603.04 |
| `cancellation` | 17,915 | 1.73% | 7,406 | -716,495.53 |
| `non_product_fee` | 5,721 | 0.55% | 5,464 | -73,573.81 |
| `neg_qty_zero_price_adjustment` | 3,392 | 0.33% | 3,392 | 0.00 |
| `pos_qty_zero_price_adjustment` | 2,593 | 0.25% | 1,960 | 0.00 |
