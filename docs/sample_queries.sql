-- Monthly revenue
SELECT
    d.year,
    d.month,
    SUM(f.total_sales) AS revenue
FROM fact_sales f
JOIN dim_date d ON f.date_key = d.date_key
GROUP BY d.year, d.month
ORDER BY d.year, d.month;

-- Top 10 products
SELECT TOP 10
    p.description,
    SUM(f.total_sales) AS revenue
FROM fact_sales f
JOIN dim_product p ON f.stock_code = p.stock_code
GROUP BY p.description
ORDER BY revenue DESC;

-- Top customers
SELECT TOP 10
    c.customer_id,
    SUM(f.total_sales) AS lifetime_value
FROM fact_sales f
JOIN dim_customer c ON f.customer_id = c.customer_id
GROUP BY c.customer_id
ORDER BY lifetime_value DESC;
