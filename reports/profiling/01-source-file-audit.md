# Task 01A — Local Source-File Audit Report

- **Audited at (UTC):** `2026-12-23T08:23:20+00:00`
- **Source file:** `data/raw/online_retail_II.xlsx`
- **Format:** `xlsx`
- **Size:** `45,622,278` bytes (`43.51` MB)
- **Sheets (`2`):** `Year 2009-2010`, `Year 2010-2011`
- **Total data rows (all sheets combined):** `1,067,371`
- **Identical headers across sheets:** `True`
- **Cross-sheet date overlap detected:** `True` (`2010-12-01 08:26:00` to `2010-12-09 20:01:00`)

## Sheet Summary

| Sheet | Columns | Data Rows | Min InvoiceDate | Max InvoiceDate |
|---|---:|---:|---|---|
| `Year 2009-2010` | 8 | 525,461 | `2009-12-01 07:45:00` | `2010-12-09 20:01:00` |
| `Year 2010-2011` | 8 | 541,910 | `2010-12-01 08:26:00` | `2011-12-09 12:50:00` |

## Schema & Nullability — `Year 2009-2010`

| Column Header | Non-Null Rows | Null / Blank Rows | Null % | Observed Python Types |
|---|---:|---:|---:|---|
| `Invoice` | 525,461 | 0 | 0.00% | `int`: 515,252, `str`: 10,209 |
| `StockCode` | 525,461 | 0 | 0.00% | `int`: 445,349, `str`: 80,112 |
| `Description` | 522,533 | 2,928 | 0.56% | `NoneType`: 2,928, `int`: 3, `str`: 522,530 |
| `Quantity` | 525,461 | 0 | 0.00% | `int`: 525,461 |
| `InvoiceDate` | 525,461 | 0 | 0.00% | `datetime`: 525,461 |
| `Price` | 525,461 | 0 | 0.00% | `float`: 519,941, `int`: 5,520 |
| `Customer ID` | 417,534 | 107,927 | 20.54% | `NoneType`: 107,927, `int`: 417,534 |
| `Country` | 525,461 | 0 | 0.00% | `str`: 525,461 |

## Schema & Nullability — `Year 2010-2011`

| Column Header | Non-Null Rows | Null / Blank Rows | Null % | Observed Python Types |
|---|---:|---:|---:|---|
| `Invoice` | 541,910 | 0 | 0.00% | `int`: 532,619, `str`: 9,291 |
| `StockCode` | 541,910 | 0 | 0.00% | `int`: 487,036, `str`: 54,874 |
| `Description` | 540,456 | 1,454 | 0.27% | `NoneType`: 1,454, `int`: 1, `str`: 540,455 |
| `Quantity` | 541,910 | 0 | 0.00% | `int`: 541,910 |
| `InvoiceDate` | 541,910 | 0 | 0.00% | `datetime`: 541,910 |
| `Price` | 541,910 | 0 | 0.00% | `float`: 537,406, `int`: 4,504 |
| `Customer ID` | 406,830 | 135,080 | 24.93% | `NoneType`: 135,080, `int`: 406,830 |
| `Country` | 541,910 | 0 | 0.00% | `str`: 541,910 |
