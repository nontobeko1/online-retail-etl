-- Top products
SELECT TOP 10
    p.description,
    SUM(f.total_sales) AS revenue
FROM fact_sales f
JOIN dim_product p ON f.product_key = p.product_key
GROUP BY p.description
ORDER BY revenue DESC;

-- Sales by country
SELECT
    c.country,
    SUM(f.total_sales) AS total_sales
FROM fact_sales f
JOIN dim_customer c ON f.customer_key = c.customer_key
GROUP BY c.country
ORDER BY total_sales DESC;
