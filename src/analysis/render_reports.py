"""Render all 7 Phase 04 Business Analysis Markdown reports from verified DuckDB evidence."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from src.config import get_project_root


def _fmt_pct(val: float | None) -> str:
    return "N/A" if val is None else f"{val:+.2f}%"


def _render_br001(ev: dict[str, Any]) -> str:
    ex = ev["executive"]
    b = ev["br001"]
    y10, y11 = b["yoy_jan_nov"][0], b["yoy_jan_nov"][1]
    rev_yoy = (y11["gross_sales"] - y10["gross_sales"]) / y10["gross_sales"] * 100
    ord_yoy = (y11["orders"] - y10["orders"]) / y10["orders"] * 100
    unit_yoy = (y11["units_sold"] - y10["units_sold"]) / y10["units_sold"] * 100
    aov10 = y10["gross_sales"] / y10["orders"]
    aov11 = y11["gross_sales"] / y11["orders"]
    aov_yoy = (aov11 - aov10) / aov10 * 100
    dist = b["order_value_distribution"]

    lines = [
        "# BR-001: Sales Performance & Trends Over Time",
        "",
        "## 1. Business Question",
        "How does sales performance change over time, and what commercial drivers "
        "(order volume vs. order value) explain observed growth and seasonality?",
        "",
        "## 2. Method",
        "- Queried `marts.mart_sales_monthly` (Layer 1 `eligible_sale` and Layer 2 "
        "`cancellation`, reconciled to `core.fact_sales_lines` after removing the 9-day "
        "Dec 2010 cross-sheet overlap and exact within-sheet duplicates).",
        "- Compared **Jan–Nov 2010 vs. Jan–Nov 2011** (11 full comparable months) to avoid "
        "partial-month distortion from December 2011 (ends `2011-12-09`).",
        "- Supplemented mean AOV with order-level median and tail percentiles to assess "
        "wholesale skew.",
        "",
        "## 3. Verified Evidence",
        "",
        "### Full-Period Governed Baseline (Dec 2009 – Dec 2011)",
        f"- **Gross Sales:** `£{ex['gross_sales']:,.2f}` | **Net Sales Proxy:** "
        f"`£{ex['net_sales_proxy']:,.2f}` | **Orders:** `{ex['orders']:,}` | "
        f"**Units Sold:** `{ex['units_sold']:,}`",
        f"- **Mean AOV:** `£{dist['mean_aov']:,.2f}` vs. **Median Order Value:** "
        f"`£{dist['median_order_value']:,.2f}` (P90: `£{dist['p90_order_value']:,.2f}`, "
        f"P99: `£{dist['p99_order_value']:,.2f}`, Max: `£{dist['max_order_value']:,.2f}`)",
        "",
        "### Comparable 11-Month YoY Performance (Jan–Nov 2010 vs. Jan–Nov 2011)",
        "",
        "| Metric | Jan–Nov 2010 | Jan–Nov 2011 | YoY Change |",
        "|---|---:|---:|---:|",
        f"| Gross Sales (GBP) | £{y10['gross_sales']:,.2f} | £{y11['gross_sales']:,.2f} "
        f"| {rev_yoy:+.2f}% |",
        f"| Net Sales Proxy (GBP) | £{y10['net_sales_proxy']:,.2f} | "
        f"£{y11['net_sales_proxy']:,.2f} | "
        f"{((y11['net_sales_proxy'] - y10['net_sales_proxy']) / y10['net_sales_proxy']) * 100:+.2f}"
        "% |",
        f"| Orders | {y10['orders']:,} | {y11['orders']:,} | {ord_yoy:+.2f}% |",
        f"| Units Sold | {y10['units_sold']:,} | {y11['units_sold']:,} | {unit_yoy:+.2f}% |",
        f"| Implied AOV (GBP) | £{aov10:,.2f} | £{aov11:,.2f} | {aov_yoy:+.2f}% |",
        "",
        "### Monthly Performance Series",
        "",
        "| Year-Month | Gross Sales (GBP) | Net Sales Proxy (GBP) | Orders | AOV (GBP) "
        "| MoM % | YoY % |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for m in b["monthly"]:
        tag = " *(partial)*" if m["is_partial_month"] else ""
        lines.append(
            f"| `{m['year_month']}`{tag} | {m['gross_sales']:,.2f} | "
            f"{m['net_sales_proxy']:,.2f} | {m['orders']:,} | {m['aov']:,.2f} | "
            f"{_fmt_pct(m['mom_pct'])} | {_fmt_pct(m['yoy_pct'])} |"
        )

    lines.extend(
        [
            "",
            "## 4. Interpretation",
            f"1. **Value-Driven Growth, Not Volume Growth:** Across comparable Jan–Nov periods, "
            f"Gross Sales rose **{rev_yoy:+.2f}% YoY** even though Orders declined "
            f"**{ord_yoy:+.2f}%** and Units Sold declined **{unit_yoy:+.2f}%**. Growth came "
            f"from higher AOV (**{aov_yoy:+.2f}%**) and higher realized unit pricing.",
            "2. **Pronounced Q4 Giftware Seasonality:** Revenue surges sharply from September "
            "through November in both years, peaking in November (`£1.44M` in Nov 2010 and "
            "`£1.46M` in Nov 2011).",
            f"3. **Right-Skewed Order Distribution:** Mean AOV (`£{dist['mean_aov']:,.2f}`) is "
            f"significantly above median order value (`£{dist['median_order_value']:,.2f}`), "
            "reflecting the impact of bulk wholesale invoices alongside standard retail orders.",
            "",
            "## 5. Limitations",
            "- December 2011 ends on `2011-12-09` (partial month) and is excluded from MoM/YoY.",
            "- No marketing calendar, discount schedule, or cost data is available to isolate "
            "promotional lift or margin impact.",
            "",
            "## 6. Potential Business Implications",
            "- Investigate the `-3.71%` YoY decline in order frequency (especially Q1–Q3 "
            "troughs) while protecting the higher-AOV mix driving top-line resilience.",
            "- Plan seasonal inventory and fulfillment capacity around the steep Sep–Nov ramp.",
            "",
        ]
    )
    return "\n".join(lines)


def _render_br002(ev: dict[str, Any]) -> str:
    b = ev["br002"]
    active_skus = sum(t["sku_count"] for t in b["pareto_tiers"] if t["tier"] != "Cancellation Only")
    core_tier = next(t for t in b["pareto_tiers"] if t["tier"] == "Top 80% Core")
    tail_tier = next(t for t in b["pareto_tiers"] if t["tier"] == "Bottom 5% Long Tail")

    lines = [
        "# BR-002: Product Contribution & Pareto Concentration",
        "",
        "## 1. Business Question",
        "Which products contribute most to sales, and how concentrated is revenue across "
        "the active SKU catalog?",
        "",
        "## 2. Method",
        "- Queried `marts.mart_product_performance` at normalized `stock_code_norm` grain "
        "(excluding verified non-product operational codes such as `DOT`, `POST`, `M`, "
        "`AMAZONFEE`, `B`, `BANK CHARGES`, `D`, `C2`, `CRUK`, `ADJUST`).",
        "- Classified all active selling SKUs into cumulative Pareto tiers (`Top 80% Core`, "
        "`Next 15% Mid`, `Bottom 5% Long Tail`).",
        "",
        "## 3. Verified Evidence",
        "",
        "### Pareto Concentration Summary",
        "",
        "| Pareto Tier | SKU Count | % of Active SKUs | Gross Sales (GBP) | % of Gross Sales |",
        "|---|---:|---:|---:|---:|",
    ]
    for t in b["pareto_tiers"]:
        sku_pct = (
            t["sku_count"] / active_skus * 100 if t["tier"] != "Cancellation Only" else 0.0
        )
        lines.append(
            f"| `{t['tier']}` | {t['sku_count']:,} | {sku_pct:.2f}% | "
            f"£{t['gross_sales']:,.2f} | {t['share_pct']:.2f}% |"
        )

    lines.extend(
        [
            "",
            "### Top 15 Products by Gross Sales",
            "",
            "| Rank | StockCode | Canonical Description | Gross Sales (GBP) | Units | Orders "
            "| ASP (GBP) | Share % | Cum % |",
            "|---:|---|---|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for p in b["top_products"]:
        lines.append(
            f"| {p['rank']} | `{p['stock_code']}` | {p['description']} | "
            f"£{p['gross_sales']:,.2f} | {p['units_sold']:,} | {p['orders']:,} | "
            f"£{p['asp']:,.2f} | {p['share_pct']:.2f}% | {p['cum_pct']:.2f}% |"
        )

    lines.extend(
        [
            "",
            "## 4. Interpretation",
            f"1. **Classic 80/20 Pareto Structure:** Just **`{core_tier['sku_count']:,}` SKUs "
            f"(`{core_tier['sku_count'] / active_skus * 100:.2f}%` of `{active_skus:,}` active "
            f"SKUs)** generate **`{core_tier['share_pct']:.2f}%`** "
            f"(`£{core_tier['gross_sales']:,.2f}`) of total product Gross Sales.",
            f"2. **Heavy Long-Tail Catalog:** **`{tail_tier['sku_count']:,}` SKUs "
            f"(`{tail_tier['sku_count'] / active_skus * 100:.2f}%` of active catalog)** "
            f"contribute only **`{tail_tier['share_pct']:.2f}%`** "
            f"(`£{tail_tier['gross_sales']:,.2f}`).",
            "3. **Outlier Watch on Rank #2 (`23843` PAPER CRAFT, LITTLE BIRDIE):** Its "
            "`£168,469.60` Gross Sales comes from a single `80,995`-unit invoice (`581483`) "
            "that was immediately cancelled (`C581484`). Evaluating Net Sales Proxy prevents "
            "mistaking cancelled one-off wholesale spikes for true hero SKUs.",
            "",
            "## 5. Limitations",
            "- No product category/department hierarchy exists in source data; analysis is "
            "strictly at SKU (`stock_code_norm`) grain.",
            "- No unit cost or margin data exists; contribution reflects top-line sales only.",
            "",
            "## 6. Potential Business Implications",
            "- Prioritize stock availability and merchandising visibility for the ~1,029 Core "
            "SKUs (especially recurring multi-order heroes like `22423`, `85123A`, `85099B`).",
            "- Review the `2,437` Bottom-5% long-tail SKUs for assortment rationalization.",
            "",
        ]
    )
    return "\n".join(lines)


def _render_br003(ev: dict[str, Any]) -> str:
    ex = ev["executive"]
    b = ev["br003"]
    c = b["concentration"]

    lines = [
        "# BR-003: Customer Revenue Concentration & RFM Segmentation",
        "",
        "## 1. Business Question",
        "How concentrated is revenue among identified customers, and how is value "
        "distributed across behavioral RFM segments?",
        "",
        "## 2. Method",
        "- Queried `marts.mart_customer_summary` (**Layer 4:** `5,852` identified customers "
        "with `>= 1` eligible sale).",
        "- Computed Lorenz/Pareto revenue concentration shares and rule-based RFM quintiles "
        "(snapshot date: `2011-12-09`).",
        f"- **Mandatory Coverage Disclosure:** Unidentified transactions (`customer_id IS NULL`) "
        f"account for **`£{ex['unidentified_gross_sales']:,.2f}` "
        f"(`{ex['unidentified_sales_share'] * 100:.2f}%`)** of total Gross Sales and are "
        "excluded from customer-level attribution.",
        "",
        "## 3. Verified Evidence",
        "",
        "### Identified Customer Concentration (`5,852` Buyers = `£17,068,567.97`)",
        f"- **Top 10 Customers (`0.17%`):** **`{c['top_10_customers_share_pct']:.2f}%`** "
        "of identified Gross Sales",
        f"- **Top 1% (~59 Customers):** **`{c['top_1pct_customers_share_pct']:.2f}%`** "
        "of identified Gross Sales",
        f"- **Top 10% (~586 Customers):** **`{c['top_10pct_customers_share_pct']:.2f}%`** "
        "of identified Gross Sales",
        f"- **Top 20% (~1,171 Customers):** **`{c['top_20pct_customers_share_pct']:.2f}%`** "
        "of identified Gross Sales",
        "",
        "### RFM Segment Breakdown",
        "",
        "| RFM Segment | Customers | % Customers | Gross Sales (GBP) | % Revenue "
        "| Avg Orders | Avg Recency (Days) | Avg LTV (GBP) |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for s in b["rfm_segments"]:
        lines.append(
            f"| `{s['segment']}` | {s['customers']:,} | {s['customer_share_pct']:.2f}% | "
            f"£{s['gross_sales']:,.2f} | {s['revenue_share_pct']:.2f}% | "
            f"{s['avg_orders']:.2f} | {s['avg_recency_days']:.1f} | £{s['avg_ltv']:,.2f} |"
        )

    lines.extend(
        [
            "",
            "### Top 10 Identified Customers by Gross Sales",
            "",
            "| Rank | Customer ID | Country | Orders | Gross Sales (GBP) "
            "| Cancel Value (GBP) | Net Sales Proxy (GBP) | Segment |",
            "|---:|---|---|---:|---:|---:|---:|---|",
        ]
    )
    for tc in b["top_customers"]:
        lines.append(
            f"| {tc['rank']} | `{tc['customer_id']}` | `{tc['country']}` | {tc['orders']:,} | "
            f"£{tc['gross_sales']:,.2f} | £{tc['cancellation_value']:,.2f} | "
            f"£{tc['net_sales_proxy']:,.2f} | `{tc['rfm_segment']}` |"
        )

    lines.extend(
        [
            "",
            "## 4. Interpretation",
            f"1. **High Key-Account Dependency:** Top 1% of buyers generate "
            f"**`{c['top_1pct_customers_share_pct']:.2f}%`** of identified revenue and Top 10% "
            f"generate **`{c['top_10pct_customers_share_pct']:.2f}%`** - characteristic of a "
            "business heavily reliant on recurring wholesale/B2B accounts.",
            "2. **Champions Anchor the Business:** The `Champions` segment delivers the "
            "majority of identified revenue with high repeat frequency and low recency.",
            "3. **Watch Customer `16446`:** Appears in Top 10 Gross Sales due to the "
            "`£168,469.60` invoice (`581483`) that was fully cancelled "
            "(`Net Sales Proxy ≈ £2.90`).",
            "",
            "## 5. Limitations",
            f"- Excludes `{ex['unidentified_sales_share'] * 100:.2f}%` of Gross Sales lacking "
            "`customer_id`.",
            "- No official B2B vs. B2C channel flag exists in source data.",
            "",
            "## 6. Potential Business Implications",
            "- Implement dedicated key-account retention tracking for Top 1% / Champions "
            "accounts (losing even a few top buyers materially impacts revenue).",
            "- Target `At Risk` (historically frequent buyers with high recency) with "
            "win-back outreach before they lapse into `Hibernating / Lost`.",
            "",
        ]
    )
    return "\n".join(lines)


def _render_br004(ev: dict[str, Any]) -> str:
    ex = ev["executive"]
    b = ev["br004"]

    lines = [
        "# BR-004: Repeat Purchasing & Cohort Retention",
        "",
        "## 1. Business Question",
        "What does repeat purchasing behavior look like, and how well do newly acquired "
        "customer cohorts retain over time?",
        "",
        "## 2. Method",
        "- Queried `marts.mart_customer_summary` and `marts.mart_cohort_retention` (Layer 4: "
        "`5,852` identified customers).",
        "- Separated `2009-12` (`is_left_censored_cohort = TRUE`) from post-Dec-2009 cohorts "
        "and excluded partial `2011-12` activity cells from milestone retention averages to "
        "avoid left- and right-censoring distortion.",
        "",
        "## 3. Verified Evidence",
        "",
        "### Repeat vs. One-Time Buyers (Full 2-Year Window)",
        "",
        "| Buyer Type | Customers | % Customers | Gross Sales (GBP) | % Revenue | Avg Orders |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for r in b["repeat_split"]:
        label = "Repeat Buyers (≥ 2 Orders)" if r["is_repeat"] else "One-Time Buyers (1 Order)"
        lines.append(
            f"| {label} | {r['customers']:,} | {r['cust_share_pct']:.2f}% | "
            f"£{r['gross_sales']:,.2f} | {r['rev_share_pct']:.2f}% | {r['avg_orders']:.2f} |"
        )

    lines.extend(
        [
            "",
            "### Uncensored Cohort Retention Milestones "
            "(Jan 2010+ Cohorts, Excl. Partial Dec 2011)",
            "",
            "| Tenure Month | Cohorts Observed | Simple Avg Retention % | Weighted Retention % |",
            "|---:|---:|---:|---:|",
        ]
    )
    for m in b["cohort_retention_milestones"]:
        lines.append(
            f"| Month {m['tenure_month']} | {m['cohorts_observed']} | "
            f"{m['avg_retention_pct']:.2f}% | {m['weighted_retention_pct']:.2f}% |"
        )

    lines.extend(
        [
            "",
            "### Left-Censored Opening Cohort (`2009-12`, Pre-Existing Base Included)",
            "",
            "| Tenure Month | Cohort Size | Active Customers | Retention % |",
            "|---:|---:|---:|---:|",
        ]
    )
    for d in b["dec09_left_censored_cohort"]:
        lines.append(
            f"| Month {d['tenure_month']} | {d['cohort_size']:,} | "
            f"{d['active_customers']:,} | {d['retention_pct']:.2f}% |"
        )

    lines.extend(
        [
            "",
            "## 4. Interpretation",
            f"1. **Strong Repeat Revenue Engine:** `{ex['repeat_customer_rate'] * 100:.2f}%` "
            "of identified customers purchase more than once across the 2-year window, "
            "generating over **95%** of identified Gross Sales.",
            "2. **Steep Month-1 Drop Followed by Stabilization:** For uncensored cohorts "
            "(Jan 2010+), monthly retention drops sharply in Month 1 (~20%) and then stabilizes "
            "around ~16%–21% through Months 6–12, indicating a durable core of recurring buyers "
            "who reorder periodically rather than every single month.",
            "3. **Left-Censoring Effect Confirmed:** The `2009-12` cohort shows dramatically "
            "higher retention (~35%–45%+) because it mixes pre-existing loyal/wholesale buyers "
            "into Month 0 - proving why separating left-censored cohorts is essential.",
            "",
            "## 5. Limitations",
            f"- Excludes `{ex['unidentified_sales_share'] * 100:.2f}%` of Gross Sales without "
            "`customer_id`.",
            "- Right censoring limits late-2011 cohorts to short tenure windows.",
            "",
            "## 6. Potential Business Implications",
            "- Focus onboarding and second-order conversion campaigns within the first 30–60 "
            "days after Month 0, where the sharpest drop-off occurs.",
            "- Track retention on quarterly/rolling-90-day windows alongside monthly cohorts "
            "for giftware/wholesale accounts with multi-month reorder cycles.",
            "",
        ]
    )
    return "\n".join(lines)


def _render_br005(ev: dict[str, Any]) -> str:
    b = ev["br005"]
    bs = b["basket_size_stats"]

    lines = [
        "# BR-005: Market Basket & Product Association Analysis",
        "",
        "## 1. Business Question",
        "Which products are most frequently purchased together, and which pairs show strong "
        "cross-sell association (Lift) beyond random chance?",
        "",
        "## 2. Method",
        "- Queried `marts.mart_product_basket` computed in SQL over eligible multi-item "
        "orders (`>= 2` distinct valid product SKUs, excluding non-product fee codes).",
        "- Evaluated top pairs by co-occurrence volume (`Support`, `Confidence`) and by "
        "`Lift` (filtered to `co_occurrence_orders >= 100` to avoid rare-item noise).",
        "",
        "## 3. Verified Evidence",
        "",
        "### Order Basket Size Distribution",
        f"- **Total Eligible Orders:** `{bs['total_orders']:,}` | **Multi-Item Orders "
        f"(≥ 2 SKUs):** `{bs['multi_item_orders']:,}` "
        f"(`{bs['multi_item_orders'] / bs['total_orders'] * 100:.2f}%`)",
        f"- **SKUs per Order:** Mean `{bs['avg_skus_per_order']}`, Median "
        f"`{bs['median_skus_per_order']}`, P95 `{bs['p95_skus_per_order']}`, "
        f"Max `{bs['max_skus_per_order']:,}`",
        "",
        "### Top 10 Product Pairs by Co-Occurrence Volume",
        "",
        "| SKU A | Product A | SKU B | Product B | Co-Orders | Support % | Conf A→B % "
        "| Conf B→A % | Lift |",
        "|---|---|---|---|---:|---:|---:|---:|---:|",
    ]
    for p in b["top_pairs_by_cooccurrence"][:10]:
        lines.append(
            f"| `{p['code_a']}` | {p['desc_a']} | `{p['code_b']}` | {p['desc_b']} | "
            f"{p['co_orders']:,} | {p['support_pct']:.2f}% | {p['conf_a_to_b_pct']:.2f}% | "
            f"{p['conf_b_to_a_pct']:.2f}% | {p['lift']:.2f} |"
        )

    lines.extend(
        [
            "",
            "### Top 10 Highest-Lift Product Pairs (Min. 100 Co-Occurrences)",
            "",
            "| SKU A | Product A | SKU B | Product B | Co-Orders | Support % | Conf A→B % "
            "| Lift |",
            "|---|---|---|---|---:|---:|---:|---:|",
        ]
    )
    for p in b["top_pairs_by_lift_min100"]:
        lines.append(
            f"| `{p['code_a']}` | {p['desc_a']} | `{p['code_b']}` | {p['desc_b']} | "
            f"{p['co_orders']:,} | {p['support_pct']:.2f}% | {p['conf_a_to_b_pct']:.2f}% | "
            f"{p['lift']:.2f} |"
        )

    lines.extend(
        [
            "",
            "## 4. Interpretation",
            "1. **Coordinated Collection Buying:** The strongest pairs are color/design "
            "siblings within the same product family (e.g., matching teacups & saucers, "
            "jumbo bags, alarm clocks, heart t-light holders) with Lift values far above `1.0`.",
            "2. **High Multi-Item Order Rate:** Over `90%` of eligible orders contain 2+ "
            "distinct SKUs (median ~15 SKUs), confirming strong natural basket-building behavior.",
            "",
            "## 5. Limitations",
            f"- Large wholesale baskets (P95 = `{bs['p95_skus_per_order']}` SKUs, max "
            f"`{bs['max_skus_per_order']:,}` SKUs) increase pairwise co-occurrence counts; "
            "bundle tests should prioritize high-Lift sibling pairs rather than raw support alone.",
            "",
            "## 6. Potential Business Implications",
            "- Create curated multi-color/collection bundles and 'Complete the Set' product "
            "page recommendations for top high-Lift pairs.",
            "- Co-locate matching collection SKUs in wholesale order sheets to lift "
            "units per order.",
            "",
        ]
    )
    return "\n".join(lines)


def _render_br006(ev: dict[str, Any]) -> str:
    b = ev["br006"]

    lines = [
        "# BR-006: Geographic Sales Performance",
        "",
        "## 1. Business Question",
        "Which countries contribute most to sales, and how do domestic (UK) and "
        "international markets compare in order volume and order value?",
        "",
        "## 2. Method",
        "- Queried `marts.mart_geography` across all `43` distinct country labels.",
        "- Segmented into `United Kingdom` vs. `International` while preserving ambiguous "
        "labels (`Unspecified`, `European Community`) transparently.",
        "",
        "## 3. Verified Evidence",
        "",
        "### Domestic vs. International Market Split",
        "",
        "| Market Group | Countries | Gross Sales (GBP) | % Revenue | Orders | AOV (GBP) "
        "| Active Customers |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for m in b["market_split"]:
        lines.append(
            f"| `{m['market_group']}` | {m['countries']} | £{m['gross_sales']:,.2f} | "
            f"{m['rev_share_pct']:.2f}% | {m['orders']:,} | £{m['aov']:,.2f} | "
            f"{m['active_customers']:,} |"
        )

    lines.extend(
        [
            "",
            "### Top 12 Countries by Gross Sales",
            "",
            "| Country | Market | Gross Sales (GBP) | Share % | Orders | Active Customers "
            "| AOV (GBP) | Cancel Rate % |",
            "|---|---|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for c in b["top_countries"]:
        lines.append(
            f"| `{c['country']}` | {c['market_group']} | £{c['gross_sales']:,.2f} | "
            f"{c['share_pct']:.2f}% | {c['orders']:,} | {c['active_customers']:,} | "
            f"£{c['aov']:,.2f} | {c['cancel_rate_pct']:.2f}% |"
        )

    lines.extend(
        [
            "",
            "## 4. Interpretation",
            "1. **Heavy UK Core:** The United Kingdom generates ~`84%` of total product Gross "
            "Sales across `36k+` orders.",
            "2. **High-AOV European Export Hubs:** Top international markets (`EIRE`, "
            "`Netherlands`, `Germany`, `France`, `Australia`) exhibit substantially higher "
            "AOVs than the UK - especially `Netherlands` and `EIRE`, indicating concentrated "
            "cross-border wholesale accounts.",
            "",
            "## 5. Limitations",
            "- Geographic granularity is limited to `Country` (no city/region/postcode).",
            "- All sales are reported in GBP without FX rate metadata; ambiguous labels "
            "(`Unspecified`, `European Community`) remain small and explicitly flagged.",
            "",
            "## 6. Potential Business Implications",
            "- Protect and expand high-AOV wholesale relationships in `EIRE`, `Netherlands`, "
            "`Germany`, `France`, and `Australia` with tailored export shipping/MOQ tiers.",
            "- Monitor `EIRE` and `UK` cancellation rates separately from smaller export markets.",
            "",
        ]
    )
    return "\n".join(lines)


def _render_br007(ev: dict[str, Any]) -> str:
    ex = ev["executive"]
    b = ev["br007"]
    sens = b["sensitivity"]

    lines = [
        "# BR-007: Cancellation Impact & Outlier Sensitivity Analysis",
        "",
        "## 1. Business Question",
        "How do cancellation records affect reported sales, and how concentrated is "
        "cancellation value across invoices and products?",
        "",
        "## 2. Method",
        "- Queried `metrics.kpi_executive_summary`, `marts.mart_cancellations_invoices`, and "
        "`marts.mart_product_performance` (Layer 2 `cancellation` records; non-product fee "
        "cancellations such as `M`/`AMAZONFEE`/`B` are excluded into Layer 3).",
        "- Conducted explicit **outlier sensitivity analysis** measuring cancellation rate "
        "with and without the top 2 extreme wholesale cancellation invoices.",
        "",
        "## 3. Verified Evidence",
        "",
        "### Gross-to-Net Sales Proxy Bridge & Outlier Sensitivity",
        f"- **Gross Sales (`KPI-001`):** `£{ex['gross_sales']:,.2f}`",
        f"- **Cancellation Value (`KPI-002`):** `£{ex['cancellation_value']:,.2f}` across "
        f"`{ex['cancellation_invoices']:,}` cancellation invoices",
        f"- **Net Sales Proxy (`KPI-003`):** `£{ex['net_sales_proxy']:,.2f}`",
        f"- **Headline Cancellation Rate (`KPI-004`):** **`{ex['cancellation_rate'] * 100:.2f}%`**",
        f"- **Top 2 Cancellation Invoices (`C581484`, `C541433`):** "
        f"`£{sens['top2_cancel']:,.2f}` = **`{sens['top2_share_of_cancels_pct']:.2f}%`** of "
        "ALL product cancellation value!",
        f"- **Cancellation Rate Excluding Top 2 Outliers:** "
        f"**`{sens['cancel_rate_ex_top2_pct']:.2f}%`** (down from "
        f"`{ex['cancellation_rate'] * 100:.2f}%`)",
        f"- **Top 10 Cancellation Invoices (`0.14%` of cancel invoices):** "
        f"`£{sens['top10_cancel']:,.2f}` = **`{sens['top10_share_of_cancels_pct']:.2f}%`** "
        "of total cancellation value",
        "",
        "### Top 10 Largest Cancellation Invoices",
        "",
        "| Invoice No | Month | Country | Customer ID | Lines | Units | Cancel Value (GBP) |",
        "|---|---|---|---|---:|---:|---:|",
    ]
    for inv in b["top_cancel_invoices"]:
        cid = inv["customer_id"] or "UNIDENTIFIED"
        lines.append(
            f"| `{inv['invoice_no']}` | `{inv['year_month']}` | `{inv['country']}` | "
            f"`{cid}` | {inv['lines']:,} | {inv['units']:,} | £{inv['value']:,.2f} |"
        )

    lines.extend(
        [
            "",
            "### Top 10 Products by Cancellation Value",
            "",
            "| StockCode | Product Description | Gross Sales (GBP) | Cancel Value (GBP) "
            "| Cancel Invoices | Cancel Rate % |",
            "|---|---|---:|---:|---:|---:|",
        ]
    )
    for p in b["top_cancelled_products"]:
        lines.append(
            f"| `{p['stock_code']}` | {p['description']} | £{p['gross_sales']:,.2f} | "
            f"£{p['cancel_value']:,.2f} | {p['cancel_invoices']:,} | {p['cancel_rate_pct']:.2f}% |"
        )

    lines.extend(
        [
            "",
            "## 4. Interpretation",
            f"1. **Extreme Concentration in Wholesale Cancellations:** Over one-third "
            f"(`{sens['top2_share_of_cancels_pct']:.2f}%`) of 2-year cancellation value comes "
            "from just two massive UK wholesale reversals (`C581484` and `C541433`).",
            "2. **Healthy Underlying Operational Rate:** Excluding those two extreme events, "
            "routine product cancellations run at a modest "
            f"**`{sens['cancel_rate_ex_top2_pct']:.2f}%`** of Gross Sales.",
            "3. **Reporting Discipline Required:** Reporting Gross Sales alone overstates "
            "true commercial volume in months with large reversals (notably Jan 2011 and "
            "Dec 2011), making side-by-side Gross Sales and Net Sales Proxy mandatory.",
            "",
            "## 5. Limitations",
            "- Source data lacks `OriginalInvoiceNo` and `CancellationReason`, preventing "
            "1-to-1 invoice matching and root-cause attribution (damage vs. order entry error).",
            "- Net Sales Proxy is an analytical metric, not audited GAAP/IFRS net revenue.",
            "",
            "## 6. Potential Business Implications",
            "- Introduce order-verification / deposit controls for wholesale orders exceeding "
            "high quantity thresholds (e.g., `>10,000` units) to prevent massive order reversals.",
            "- Audit recurringly cancelled fragile/ceramic SKUs (e.g., `22423` Regency "
            "Cakestand) for packaging or fulfillment quality issues.",
            "",
        ]
    )
    return "\n".join(lines)


def run_render_all_reports() -> list[Path]:
    """Render all 7 business analysis reports from 00-business-analysis-evidence.json."""
    root = get_project_root()
    out_dir = root / "reports" / "business-analysis"
    ev_path = out_dir / "00-business-analysis-evidence.json"
    ev = json.loads(ev_path.read_text(encoding="utf-8"))

    renderers = [
        ("01-sales-performance-and-trends.md", _render_br001),
        ("02-product-contribution-and-pareto.md", _render_br002),
        ("03-customer-concentration-and-rfm.md", _render_br003),
        ("04-repeat-purchase-and-cohort-retention.md", _render_br004),
        ("05-market-basket-association.md", _render_br005),
        ("06-geographic-performance.md", _render_br006),
        ("07-cancellation-impact-analysis.md", _render_br007),
    ]

    written: list[Path] = []
    for filename, fn in renderers:
        path = out_dir / filename
        path.write_text(fn(ev), encoding="utf-8")
        written.append(path)
    return written


if __name__ == "__main__":
    paths = run_render_all_reports()
    print(f"Generated {len(paths)} business analysis reports:")
    for p in paths:
        print(f"  - {p.name}")
