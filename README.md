Online Retail ETL Pipeline
Python → SQL Server | Data Engineering Portfolio Project

*Project Overview*
This project implements a production-style end-to-end ETL pipeline that extracts raw retail transaction data, applies data quality and business transformations, and loads the results into a SQL Server star-schema data warehouse suitable for analytics and reporting.

The pipeline is fully automated and can be re-run safely without duplicating dimension data.

*Architecture Overview*
Source → Transform → Warehouse

arduino
Copy code
CSV File
   ↓
Python (Pandas)
   ↓
staging_sales
   ↓
dim_customer | dim_product | dim_date
   ↓
fact_sales
📎 Architecture diagram available in /docs/architecture.png

*Technologies Used*
Python 3

Pandas

SQLAlchemy

pyodbc

Microsoft SQL Server

SQL Server Management Studio (SSMS)

Git & GitHub

*Transformation & Data Quality Rules*
The ETL process enforces realistic business constraints:

Excluded cancelled invoices (InvoiceNo starting with C)

Removed records with null CustomerID

Filtered invalid quantities and prices (Quantity > 0, UnitPrice > 0)

Converted dates to proper datetime format

Generated derived metric: TotalSales

Normalised column naming conventions

Enforced primary keys and foreign keys

*Data Warehouse Schema (Star Schema)*
Staging
staging_sales — raw cleaned transactional data

Dimensions
dim_customer (customer_id, country)

dim_product (stock_code, description, unit_price)

dim_date (date_key, year, month, day)

Fact
fact_sales

date_key

customer_id

stock_code

quantity

unit_price

total_sales

Schema diagram available in /docs/star_schema.png

How to Run the Pipeline
*1. Prerequisites*
Microsoft SQL Server running locally

SQL Server ODBC Driver 17 installed

Python virtual environment activated

*2. Execute ETL*

python etl/run_etl.py
This script will:

Extract & clean raw data

Load staging tables

Upsert dimension tables

Reload fact table safely

Log row counts and execution progress

*Example Analytics Use Cases*
The warehouse supports queries such as:

Monthly revenue trends

Top products by total sales

Customer purchase behaviour

Sales by country

Time-based performance analysis

Example queries included in /docs/sample_queries.sql.

*Logging & Reliability*
Step-level logging for each ETL stage

Batch inserts for performance

Idempotent design (safe re-runs)

Clear error messages for debugging