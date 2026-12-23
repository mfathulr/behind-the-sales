"""Generate lightweight SVG EDA visual and Markdown summary from 01E/01F profile."""

from __future__ import annotations

import json
from pathlib import Path

from behind_the_sales.config import get_project_root


def build_monthly_svg(monthly: list[dict]) -> str:
    """Create a clean, dependency-free SVG bar chart of raw monthly positive sales value."""
    width, height = 980, 360
    pad_l, pad_r, pad_t, pad_b = 75, 25, 45, 70
    chart_w = width - pad_l - pad_r
    chart_h = height - pad_t - pad_b

    max_val = max((m["pos_value"] for m in monthly), default=1.0)
    bar_step = chart_w / max(len(monthly), 1)
    bar_w = max(bar_step * 0.68, 8)

    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" style="font-family:Segoe UI,Arial,sans-serif;'
        f'background:#ffffff;">',
        '<text x="75" y="26" font-size="16" font-weight="700" fill="#1e293b">'
        "Monthly Raw Positive Sales Value (GBP) — Before Overlap Removal</text>",
        '<text x="75" y="42" font-size="11" fill="#64748b">'
        "Note: 2010-12 is inflated by 9-day cross-sheet overlap (22,523 duplicate rows); "
        "2011-12 is partial (ends Dec 9).</text>",
    ]

    # Grid lines
    for frac in (0.0, 0.25, 0.5, 0.75, 1.0):
        y = pad_t + chart_h * (1 - frac)
        val_k = (max_val * frac) / 1000
        svg.append(
            f'<line x1="{pad_l}" y1="{y:.1f}" x2="{width - pad_r}" y2="{y:.1f}" '
            f'stroke="#e2e8f0" stroke-width="1"/>'
        )
        svg.append(
            f'<text x="{pad_l - 8}" y="{y + 4:.1f}" font-size="10" text-anchor="end" '
            f'fill="#475569">£{val_k:,.0f}k</text>'
        )

    for idx, row in enumerate(monthly):
        x = pad_l + idx * bar_step + (bar_step - bar_w) / 2
        h = (row["pos_value"] / max_val) * chart_h if max_val else 0
        y = pad_t + chart_h - h
        ym = row["year_month"]
        if ym == "2010-12":
            fill = "#d97706"  # Amber highlight for overlap month
        elif ym == "2011-12":
            fill = "#94a3b8"  # Slate for partial final month
        else:
            fill = "#2563eb"
        svg.append(
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{bar_w:.1f}" height="{h:.1f}" '
            f'rx="2" fill="{fill}"><title>{ym}: £{row["pos_value"]:,.2f}</title></rect>'
        )
        lx = x + bar_w / 2
        ly = pad_t + chart_h + 14
        svg.append(
            f'<text x="{lx:.1f}" y="{ly:.1f}" font-size="9" text-anchor="end" '
            f'fill="#334155" transform="rotate(-45 {lx:.1f} {ly:.1f})">{ym}</text>'
        )

    # Legend
    svg.extend(
        [
            '<rect x="700" y="16" width="10" height="10" fill="#2563eb"/>',
            '<text x="714" y="25" font-size="10" fill="#334155">Regular Month</text>',
            '<rect x="795" y="16" width="10" height="10" fill="#d97706"/>',
            '<text x="809" y="25" font-size="10" fill="#334155">2010-12 Overlap</text>',
            '<rect x="895" y="16" width="10" height="10" fill="#94a3b8"/>',
            '<text x="909" y="25" font-size="10" fill="#334155">2011-12 Partial</text>',
            "</svg>",
        ]
    )
    return "\n".join(svg)


def run_eda_summary() -> tuple[Path, Path]:
    """Generate 01g_monthly_raw_trend.svg and 01g-initial-eda-summary.md."""
    root = get_project_root()
    profile_path = root / "reports" / "profiling" / "01e_01f_raw_profile.json"
    profile = json.loads(profile_path.read_text(encoding="utf-8"))
    monthly = profile["monthly_raw_summary"]

    svg_path = root / "reports" / "profiling" / "01g_monthly_raw_trend.svg"
    md_path = root / "reports" / "profiling" / "01g-initial-eda-summary.md"

    svg_path.write_text(build_monthly_svg(monthly), encoding="utf-8")

    lines = [
        "# Task 01G — Initial Exploratory Data Analysis (Raw Layer)",
        "",
        "> **Caution:** Figures below reflect `raw.online_retail_lines` **before** Phase 02 "
        "cleaning, cross-sheet overlap removal (`2010-12`), and non-product code exclusion. "
        "They are diagnostic baselines, not final KPIs.",
        "",
        "![Monthly Raw Positive Sales Value](01g_monthly_raw_trend.svg)",
        "",
        "## Key Initial Observations",
        "",
        "1. **Clear Q4 Seasonality:** Monthly positive sales value climbs sharply in "
        "September–November across both 2010 and 2011, consistent with giftware retail demand.",
        "2. **Artificial Spike in `2010-12`:** Raw `2010-12` is visibly inflated because "
        "`Year 2009-2010` and `Year 2010-2011` both contain `22,523` identical rows for "
        "1–9 December 2010.",
        "3. **Partial Final Month (`2011-12`):** Ends on `2011-12-09 12:50:00` and includes "
        "the single largest cancellation pair (`581483` / `C581484`, ±£168,469.60).",
        "4. **Heavy UK Concentration:** `United Kingdom` accounts for ~85.2% of raw positive "
        "sales value, followed by `EIRE`, `Netherlands`, `Germany`, and `France`.",
        "5. **Right-Skewed Quantities & Line Values:** Median `quantity = 3` and median "
        "`line_amount = £9.90`, whereas P99 `line_amount = £180.00` and max reaches "
        "`£168,469.60`, confirming a mix of small retail orders and large wholesale buyers.",
        "",
        "## Monthly Raw Summary Table",
        "",
        "| Year-Month | Raw Rows | Positive Invoices | Raw Positive Value (GBP) | "
        "C-Prefix Cancel Value (GBP) |",
        "|---|---:|---:|---:|---:|",
    ]
    for m in monthly:
        note = ""
        if m["year_month"] == "2010-12":
            note = " *(overlap)*"
        elif m["year_month"] == "2011-12":
            note = " *(partial)*"
        lines.append(
            f"| `{m['year_month']}`{note} | {m['total_rows']:,} | {m['pos_invoices']:,} | "
            f"{m['pos_value']:,.2f} | {m['cancel_value']:,.2f} |"
        )
    lines.append("")
    md_path.write_text("\n".join(lines), encoding="utf-8")
    return svg_path, md_path


if __name__ == "__main__":
    svg_out, md_out = run_eda_summary()
    print(f"SVG visual written to: {svg_out}")
    print(f"EDA summary written to: {md_out}")
