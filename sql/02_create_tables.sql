USE OnlineRetailDW;
GO

CREATE TABLE dim_customer (
    customer_key INT IDENTITY PRIMARY KEY,
    customer_id INT UNIQUE,
    country NVARCHAR(100)
);

CREATE TABLE dim_product (
    product_key INT IDENTITY PRIMARY KEY,
    stock_code NVARCHAR(50) UNIQUE,
    description NVARCHAR(255)
);

CREATE TABLE dim_date (
    date_key INT PRIMARY KEY,
    full_date DATE,
    year INT,
    month INT,
    day INT
);

CREATE TABLE fact_sales (
    sales_key INT IDENTITY PRIMARY KEY,
    customer_key INT,
    product_key INT,
    date_key INT,
    quantity INT,
    unit_price DECIMAL(10,2),
    total_sales DECIMAL(12,2),
    FOREIGN KEY (customer_key) REFERENCES dim_customer(customer_key),
    FOREIGN KEY (product_key) REFERENCES dim_product(product_key),
    FOREIGN KEY (date_key) REFERENCES dim_date(date_key)
);
