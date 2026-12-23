# Task 01F — Data Quality Profile (`raw.online_retail_lines`)

- **Profiled at (UTC):** `2026-12-23T08:42:20+00:00`
- **Total raw rows:** `1,067,371`

## 1. Cross-Sheet Date Overlap (`2010-12-01` to `2010-12-09`)

- Rows in `Year 2009-2010` during overlap window: **`22,523`** (`22,202` distinct)
- Rows in `Year 2010-2011` during overlap window: **`22,523`** (`22,202` distinct)
- Exact shared distinct rows across both sheets: **`22,202`**

## 2. Exact Duplicate Rows (Across 8 Source Business Columns)

- Combined excess duplicate rows: **`34,335`**
- `Year 2009-2010`: `6,865` excess rows out of `525,461`
- `Year 2010-2011`: `5,268` excess rows out of `541,910`

## 3. Mutually Exclusive Transaction Classification (100% of Raw Rows)

| Bucket | Row Count | % of Raw Rows | Sum of Line Amount (GBP) |
|---|---:|---:|---:|
| `positive_sale_candidate` | 1,041,670 | 97.59% | 20,972,594.57 |
| `cancellation_c_prefix_neg_qty_pos_price` | 19,493 | 1.83% | -1,527,041.43 |
| `non_c_neg_qty_zero_price` | 3,457 | 0.32% | 0.00 |
| `non_c_pos_qty_zero_price` | 2,745 | 0.26% | 0.00 |
| `non_c_negative_price_adjustment` | 5 | 0.00% | -158,676.14 |
| `cancellation_c_prefix_other` | 1 | 0.00% | 373.57 |

## 4. Missing `customer_id` Impact on Positive Sales Candidates

| Has `customer_id` | Row Count | Distinct Invoices | Gross Value (GBP) | % Value |
|---|---:|---:|---:|---:|
| `True` | 805,549 | 36,969 | 17,743,429.18 | 84.60% |
| `False` | 236,121 | 3,108 | 3,229,165.39 | 15.40% |

## 5. Multi-Description `stock_code` Summary

- Distinct `stock_code` with non-null description: `4,950`
- `stock_code` with >1 distinct description: **`1,214`** (max `9` descriptions for a single code)

## 6. Top 25 Non-Standard `stock_code` Values (Potential Non-Product / Fee Codes)

| `stock_code` | Sample Description | Rows | Positive Value (GBP) | Net Value (GBP) |
|---|---|---:|---:|---:|
| `DOT` | `DOTCOM POSTAGE` | 1,446 | 322,657.48 | 322,647.47 |
| `AMAZONFEE` | `AMAZON FEE` | 43 | 34,009.13 | -260,763.58 |
| `B` | `Adjust bad debt` | 6 | 11,062.06 | -147,614.08 |
| `POST` | `POSTAGE` | 2,122 | 127,597.42 | 112,341.00 |
| `M` | `Manual` | 1,421 | 340,716.28 | -82,796.32 |
| `BANK CHARGES` | `Bank Charges` | 102 | 534.24 | -35,562.63 |
| `D` | `Discount` | 177 | 397.89 | -13,484.54 |
| `C2` | `CARRIAGE` | 282 | 13,676.00 | 13,386.00 |
| `CRUK` | `CRUK Commission` | 16 | 0.00 | -7,933.43 |
| `ADJUST` | `Adjustment by john on 26/01/2010 16` | 67 | 8,897.93 | 6,835.24 |
| `S` | `SAMPLES` | 104 | 136.85 | -6,065.80 |
| `ADJUST2` | `Adjustment by Peter on Jun 25 2010 ` | 3 | 731.05 | 731.05 |
| `gift_0001_30` | `Dotcomgiftshop Gift Voucher £30.00` | 29 | 610.09 | 610.09 |
| `gift_0001_20` | `Dotcomgiftshop Gift Voucher £20.00` | 29 | 471.06 | 471.06 |
| `DCGSSGIRL` | `GIRLS PARTY BAG` | 25 | 295.63 | 295.63 |
| `DCGS0076` | `SUNJAR LED NIGHT NIGHT LIGHT` | 15 | 292.09 | 292.09 |
| `gift_0001_50` | `Dotcomgiftshop Gift Voucher £50.00` | 8 | 253.59 | 253.59 |
| `DCGSSBOY` | `BOYS PARTY BAG` | 23 | 251.35 | 251.35 |
| `TEST001` | `This is a test product.` | 15 | 225.00 | 202.50 |
| `gift_0001_40` | `Dotcomgiftshop Gift Voucher £40.00` | 7 | 166.09 | 166.09 |
| `gift_0001_10` | `Dotcomgiftshop Gift Voucher £10.00` | 16 | 126.21 | 126.21 |
| `DCGS0069` | `OOH LA LA DOGS COLLAR` | 6 | 80.31 | 80.31 |
| `DCGS0004` | `HAYNES CAMPER SHOULDER BAG` | 5 | 67.94 | 67.94 |
| `gift_0001_70` | `Dotcomgiftshop Gift Voucher £70.00` | 3 | 59.57 | 59.57 |
| `PADS` | `PADS TO MATCH ALL CUSHIONS` | 19 | 0.02 | -36.58 |

## 7. Distinct `country` Values (`43` Total)

| Country | Rows | Positive Value (GBP) |
|---|---:|---:|
| `United Kingdom` | 981,330 | 17,870,977.78 |
| `EIRE` | 17,866 | 664,431.78 |
| `Netherlands` | 5,140 | 554,232.34 |
| `Germany` | 17,624 | 431,262.46 |
| `France` | 14,330 | 356,944.60 |
| `Australia` | 1,913 | 169,968.11 |
| `Spain` | 3,811 | 109,178.53 |
| `Switzerland` | 3,189 | 101,011.29 |
| `Sweden` | 1,364 | 91,903.72 |
| `Denmark` | 817 | 69,862.19 |
| `Belgium` | 3,123 | 65,753.42 |
| `Norway` | 1,455 | 60,109.62 |
| `Portugal` | 2,620 | 58,016.65 |
| `Japan` | 582 | 47,138.39 |
| `Channel Islands` | 1,664 | 44,996.76 |

*Remaining countries (28):* `Italy`, `Finland`, `Singapore`, `Cyprus`, `Hong Kong`, `Austria`, `Greece`, `Israel`, `United Arab Emirates`, `Unspecified`, `Poland`, `USA`, `Malta`, `Lithuania`, `Iceland`, `Canada`, `RSA`, `Bahrain`, `Thailand`, `Lebanon`, `Brazil`, `European Community`, `Bermuda`, `Korea`, `Czech Republic`, `West Indies`, `Saudi Arabia`, `Nigeria`

## 8. Extreme Line Outliers (Top 5 Positive & Top 5 Negative)

| Type | Sheet | Invoice | StockCode | Qty | Price | Line Amount (GBP) | Country |
|---|---|---|---|---:|---:|---:|---|
| Positive | `Year 2010-2011` | `581483` | `23843` | 80,995 | 2.08 | 168,469.60 | `United Kingdom` |
| Positive | `Year 2010-2011` | `541431` | `23166` | 74,215 | 1.04 | 77,183.60 | `United Kingdom` |
| Positive | `Year 2010-2011` | `556444` | `22502` | 60 | 649.50 | 38,970.00 | `United Kingdom` |
| Positive | `Year 2009-2010` | `512771` | `M` | 1 | 25,111.09 | 25,111.09 | `United Kingdom` |
| Positive | `Year 2009-2010` | `530715` | `84347` | 9,360 | 1.69 | 15,818.40 | `United Kingdom` |
| Negative | `Year 2010-2011` | `C581484` | `23843` | -80,995 | 2.08 | -168,469.60 | `United Kingdom` |
| Negative | `Year 2010-2011` | `C541433` | `23166` | -74,215 | 1.04 | -77,183.60 | `United Kingdom` |
| Negative | `Year 2009-2010` | `A506401` | `B` | 1 | -53,594.36 | -53,594.36 | `United Kingdom` |
| Negative | `Year 2009-2010` | `A516228` | `B` | 1 | -44,031.79 | -44,031.79 | `United Kingdom` |
| Negative | `Year 2010-2011` | `C556445` | `M` | -1 | 38,970.00 | -38,970.00 | `United Kingdom` |
