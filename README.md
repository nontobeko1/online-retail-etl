# Online Retail ETL Pipeline (Python → SQL Server)

## 📌 Project Overview
This project implements a complete **end-to-end ETL pipeline** using Python and Microsoft SQL Server.
It extracts raw transactional retail data, transforms it into clean analytics-ready data, and loads it
into a **star-schema data warehouse**.

## 🧱 Architecture
CSV → Python (Pandas) → Staging Tables → Dimensions → Fact Table

## ⚙️ Technologies Used
- Python 3
- Pandas
- SQLAlchemy
- pyodbc
- Microsoft SQL Server
- SSMS
- Git & GitHub

## 📊 Data Processing Logic
- Removed cancelled invoices
- Removed null customers
- Filtered invalid quantities and prices
- Generated `TotalSales`
- Normalized date formats
- Enforced primary and foreign keys

## 🗄️ Warehouse Schema
- `staging_sales`
- `dim_customer`
- `dim_product`
- `dim_date`
- `fact_sales`

## ▶️ How to Run
```bash
python etl/run_etl.py
