-- 1. Monthly Revenue, Profit & MoM Growth % using CTE + LAG()
WITH monthly AS (
    SELECT
        strftime('%Y-%m', order_date) AS month,
        COUNT(*) AS order_count,
        ROUND(SUM(total_amount), 2) AS revenue,
        ROUND(SUM(profit_amount), 2) AS profit,
        ROUND(AVG(total_amount), 2) AS avg_order_value
    FROM orders
    GROUP BY strftime('%Y-%m', order_date)
)
SELECT
    month,
    order_count,
    revenue,
    profit,
    avg_order_value,
    ROUND((revenue - LAG(revenue) OVER (ORDER BY month)) * 100.0 / NULLIF(LAG(revenue) OVER (ORDER BY month), 0), 2) AS mom_growth_pct
FROM monthly
ORDER BY month;

-- 2. Regional Revenue & Margin Performance
SELECT
    c.region,
    COUNT(DISTINCT c.customer_id) AS customers,
    COUNT(o.order_id) AS total_orders,
    ROUND(SUM(o.total_amount), 2) AS revenue,
    ROUND(SUM(o.profit_amount), 2) AS profit,
    ROUND(SUM(o.profit_amount) * 100.0 / NULLIF(SUM(o.total_amount), 0), 2) AS profit_margin_pct
FROM customers c
JOIN orders o ON c.customer_id = o.customer_id
GROUP BY c.region
ORDER BY revenue DESC;

-- 3. Top Products Ranked Within Each Category (DENSE_RANK)
WITH prod_sales AS (
    SELECT
        category,
        product_name,
        SUM(quantity) AS units_sold,
        ROUND(SUM(line_revenue), 2) AS revenue
    FROM order_items
    GROUP BY category, product_name
)
SELECT
    category,
    product_name,
    units_sold,
    revenue,
    DENSE_RANK() OVER (PARTITION BY category ORDER BY revenue DESC) AS category_rank
FROM prod_sales
ORDER BY category, category_rank;

-- 4. Discount Impact Analysis
SELECT
    discount_pct,
    COUNT(*) AS orders,
    ROUND(AVG(total_amount), 2) AS avg_revenue,
    ROUND(AVG(profit_amount * 100.0 / NULLIF(total_amount, 0)), 2) AS avg_margin_pct
FROM orders
GROUP BY discount_pct
ORDER BY discount_pct;
