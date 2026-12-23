# Task 01G — Initial Exploratory Data Analysis (Raw Layer)

> **Caution:** Figures below reflect `raw.online_retail_lines` **before** Phase 02 cleaning, cross-sheet overlap removal (`2010-12`), and non-product code exclusion. They are diagnostic baselines, not final KPIs.

![Monthly Raw Positive Sales Value](01g_monthly_raw_trend.svg)

## Key Initial Observations

1. **Clear Q4 Seasonality:** Monthly positive sales value climbs sharply in September–November across both 2010 and 2011, consistent with giftware retail demand.
2. **Artificial Spike in `2010-12`:** Raw `2010-12` is visibly inflated because `Year 2009-2010` and `Year 2010-2011` both contain `22,523` identical rows for 1–9 December 2010.
3. **Partial Final Month (`2011-12`):** Ends on `2011-12-09 12:50:00` and includes the single largest cancellation pair (`581483` / `C581484`, ±£168,469.60).
4. **Heavy UK Concentration:** `United Kingdom` accounts for ~85.2% of raw positive sales value, followed by `EIRE`, `Netherlands`, `Germany`, and `France`.
5. **Right-Skewed Quantities & Line Values:** Median `quantity = 3` and median `line_amount = £9.90`, whereas P99 `line_amount = £180.00` and max reaches `£168,469.60`, confirming a mix of small retail orders and large wholesale buyers.

## Monthly Raw Summary Table

| Year-Month | Raw Rows | Positive Invoices | Raw Positive Value (GBP) | C-Prefix Cancel Value (GBP) |
|---|---:|---:|---:|---:|
| `2009-12` | 45,228 | 1,682 | 825,685.76 | 25,838.65 |
| `2010-01` | 31,555 | 1,105 | 652,708.50 | 28,675.61 |
| `2010-02` | 29,388 | 1,201 | 553,339.74 | 20,621.88 |
| `2010-03` | 41,511 | 1,681 | 833,570.13 | 67,721.37 |
| `2010-04` | 34,057 | 1,462 | 681,528.99 | 37,354.20 |
| `2010-05` | 35,323 | 1,500 | 659,858.86 | 44,536.03 |
| `2010-06` | 39,983 | 1,645 | 752,270.14 | 72,483.53 |
| `2010-07` | 33,383 | 1,529 | 650,712.94 | 31,444.79 |
| `2010-08` | 33,306 | 1,425 | 697,274.91 | 40,498.57 |
| `2010-09` | 42,091 | 1,839 | 924,333.01 | 70,682.58 |
| `2010-10` | 59,098 | 2,301 | 1,165,483.91 | 81,389.69 |
| `2010-11` | 78,015 | 2,747 | 1,470,272.48 | 47,617.84 |
| `2010-12` *(overlap)* | 65,004 | 1,559 | 1,262,598.79 | 136,153.32 |
| `2011-01` | 35,147 | 1,086 | 691,364.56 | 131,364.30 |
| `2011-02` | 27,707 | 1,100 | 523,631.89 | 25,569.24 |
| `2011-03` | 36,748 | 1,454 | 717,639.36 | 34,372.28 |
| `2011-04` | 29,916 | 1,246 | 537,808.62 | 44,601.50 |
| `2011-05` | 37,030 | 1,681 | 770,536.02 | 47,202.51 |
| `2011-06` | 36,874 | 1,533 | 761,739.90 | 70,616.78 |
| `2011-07` | 39,518 | 1,475 | 719,221.19 | 37,921.08 |
| `2011-08` | 35,284 | 1,361 | 759,138.38 | 54,333.75 |
| `2011-09` | 50,226 | 1,837 | 1,058,590.17 | 38,902.55 |
| `2011-10` | 60,742 | 2,040 | 1,154,979.30 | 84,274.63 |
| `2011-11` | 84,711 | 2,769 | 1,509,496.33 | 47,740.08 |
| `2011-12` *(partial)* | 25,526 | 819 | 638,810.68 | 205,124.67 |
