-- Phase 03: Market basket / product pair association mart (BR-005)
-- Grain: 1 row per undirected product pair (stock_code_a < stock_code_b) with >= 20 co-occurrences

CREATE OR REPLACE TABLE marts.mart_product_basket AS
WITH invoice_products AS (
    SELECT DISTINCT
        invoice_no,
        stock_code_norm
    FROM core.fact_sales_lines
    WHERE record_category = 'eligible_sale'
),
multi_item_invoices AS (
    SELECT invoice_no
    FROM invoice_products
    GROUP BY invoice_no
    HAVING COUNT(*) >= 2
),
eligible_lines AS (
    SELECT ip.invoice_no, ip.stock_code_norm
    FROM invoice_products ip
    INNER JOIN multi_item_invoices m ON ip.invoice_no = m.invoice_no
),
total_baskets AS (
    SELECT COUNT(DISTINCT invoice_no) AS total_multi_item_orders
    FROM eligible_lines
),
product_orders AS (
    SELECT stock_code_norm, COUNT(DISTINCT invoice_no) AS item_orders
    FROM eligible_lines
    GROUP BY stock_code_norm
),
pairs AS (
    SELECT
        a.stock_code_norm AS stock_code_a,
        b.stock_code_norm AS stock_code_b,
        COUNT(*) AS co_occurrence_orders
    FROM eligible_lines a
    INNER JOIN eligible_lines b
        ON a.invoice_no = b.invoice_no
       AND a.stock_code_norm < b.stock_code_norm
    GROUP BY a.stock_code_norm, b.stock_code_norm
    HAVING COUNT(*) >= 20
)
SELECT
    p.stock_code_a,
    pa.canonical_description AS description_a,
    p.stock_code_b,
    pb.canonical_description AS description_b,
    p.co_occurrence_orders,
    oa.item_orders AS orders_a,
    ob.item_orders AS orders_b,
    tb.total_multi_item_orders,
    ROUND(CAST(p.co_occurrence_orders AS DOUBLE) / tb.total_multi_item_orders, 6) AS support,
    ROUND(CAST(p.co_occurrence_orders AS DOUBLE) / oa.item_orders, 6) AS confidence_a_to_b,
    ROUND(CAST(p.co_occurrence_orders AS DOUBLE) / ob.item_orders, 6) AS confidence_b_to_a,
    ROUND(
        (CAST(p.co_occurrence_orders AS DOUBLE) / tb.total_multi_item_orders)
        / (
            (CAST(oa.item_orders AS DOUBLE) / tb.total_multi_item_orders)
            * (CAST(ob.item_orders AS DOUBLE) / tb.total_multi_item_orders)
        ),
        4
    ) AS lift
FROM pairs p
CROSS JOIN total_baskets tb
INNER JOIN product_orders oa ON p.stock_code_a = oa.stock_code_norm
INNER JOIN product_orders ob ON p.stock_code_b = ob.stock_code_norm
INNER JOIN core.dim_product pa ON p.stock_code_a = pa.stock_code_norm
INNER JOIN core.dim_product pb ON p.stock_code_b = pb.stock_code_norm
ORDER BY p.co_occurrence_orders DESC, lift DESC;
