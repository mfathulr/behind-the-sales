# Task 01E — DuckDB Raw Schema Profile (`raw.online_retail_lines`)

- **Profiled at (UTC):** `2026-12-23T08:42:20+00:00`
- **Total rows:** `1,067,371`

## Column Schema, Nullability & Ranges

| Column | DuckDB Type | Null Count | Null % | Distinct | Min | Max |
|---|---|---:|---:|---:|---|---|
| `invoice` | `VARCHAR` | 0 | 0.00% | 53,628 | `489434` | `C581569` |
| `stock_code` | `VARCHAR` | 0 | 0.00% | 5,305 | `10002` | `m` |
| `description` | `VARCHAR` | 4,382 | 0.41% | 5,698 | `  DOORMAT UNION JACK GUNS AND ROSES` | `wrongly sold sets` |
| `quantity` | `BIGINT` | 0 | 0.00% | 1,057 | `-80995` | `80995` |
| `invoice_date` | `TIMESTAMP` | 0 | 0.00% | 47,635 | `2009-12-01 07:45:00` | `2011-12-09 12:50:00` |
| `price` | `DOUBLE` | 0 | 0.00% | 2,807 | `-53594.36` | `38970.0` |
| `customer_id` | `VARCHAR` | 243,007 | 22.77% | 5,942 | `12346` | `18287` |
| `country` | `VARCHAR` | 0 | 0.00% | 43 | `Australia` | `West Indies` |
| `source_file` | `VARCHAR` | 0 | 0.00% | 1 | `online_retail_II.xlsx` | `online_retail_II.xlsx` |
| `source_sheet` | `VARCHAR` | 0 | 0.00% | 2 | `Year 2009-2010` | `Year 2010-2011` |
| `source_row_number` | `BIGINT` | 0 | 0.00% | 541,910 | `1` | `541910` |
| `ingested_at_utc` | `TIMESTAMP WITH TIME ZONE` | 0 | 0.00% | 1 | `2026-12-23 15:41:12.955857+07` | `2026-12-23 15:41:12.955857+07` |

## Numeric Distribution Quantiles

| Field | Min | P01 | P25 | Median | P75 | P99 | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| `quantity` | -80,995.00 | -3.00 | 1.00 | 3.00 | 10.00 | 100.00 | 80,995.00 |
| `price` | -53,594.36 | 0.21 | 1.25 | 2.10 | 4.15 | 18.00 | 38,970.00 |
| `line_amount` | -168,469.60 | -7.95 | 3.75 | 9.90 | 17.70 | 180.00 | 168,469.60 |
