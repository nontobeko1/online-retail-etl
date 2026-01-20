import os
from pathlib import Path
from urllib.parse import quote_plus

import pandas as pd
import pyodbc
from sqlalchemy import create_engine, text
from logger import get_logger

logger = get_logger()

# -----------------------------
# Paths
# -----------------------------
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
CLEAN_FILE = DATA_DIR / "online_retail_clean.csv"

# -----------------------------
# SQL Server settings
# -----------------------------
SQL_SERVER = os.getenv("SQL_SERVER", "localhost")
SQL_DATABASE = os.getenv("SQL_DATABASE", "OnlineRetailDW")
SQL_DRIVER = os.getenv("SQL_DRIVER", "ODBC Driver 17 for SQL Server")

# Default to Trusted Connection to avoid blank username/password errors
SQL_TRUSTED = os.getenv("SQL_TRUSTED_CONNECTION", "yes").lower() in ("1", "true", "yes")
SQL_USERNAME = os.getenv("SQL_USERNAME", "")
SQL_PASSWORD = os.getenv("SQL_PASSWORD", "")

SCHEMA = os.getenv("SQL_SCHEMA", "dbo")

# We will enforce these exact columns in staging_sales
STAGING_TABLE = "staging_sales"
STAGING_COLS = [
    ("invoice_no", "NVARCHAR(50) NULL"),
    ("stock_code", "NVARCHAR(20) NULL"),
    ("description", "NVARCHAR(255) NULL"),
    ("quantity", "INT NULL"),
    ("invoice_date", "DATETIME NULL"),
    ("unit_price", "DECIMAL(10,2) NULL"),
    ("customer_id", "INT NULL"),
    ("country", "NVARCHAR(50) NULL"),
    ("total_sales", "DECIMAL(12,2) NULL"),
]


# -----------------------------
# Connections
# -----------------------------
def build_odbc_str() -> str:
    if SQL_TRUSTED:
        return (
            f"DRIVER={{{SQL_DRIVER}}};"
            f"SERVER={SQL_SERVER};"
            f"DATABASE={SQL_DATABASE};"
            "Trusted_Connection=yes;"
            "TrustServerCertificate=yes;"
        )
    else:
        if not SQL_USERNAME or not SQL_PASSWORD:
            raise ValueError(
                "SQL_TRUSTED_CONNECTION is set to no, but SQL_USERNAME/SQL_PASSWORD are missing."
            )
        return (
            f"DRIVER={{{SQL_DRIVER}}};"
            f"SERVER={SQL_SERVER};"
            f"DATABASE={SQL_DATABASE};"
            f"UID={SQL_USERNAME};"
            f"PWD={SQL_PASSWORD};"
            "TrustServerCertificate=yes;"
        )


def sqlalchemy_engine():
    odbc_str = build_odbc_str()
    conn_str = "mssql+pyodbc:///?odbc_connect=" + quote_plus(odbc_str)
    return create_engine(conn_str, fast_executemany=True)


def pyodbc_conn():
    return pyodbc.connect(build_odbc_str())


# -----------------------------
# Data preparation
# -----------------------------
def normalize_df_columns(df: pd.DataFrame) -> pd.DataFrame:
    # rename original Online Retail dataset columns -> snake_case
    rename_map = {
        "InvoiceNo": "invoice_no",
        "StockCode": "stock_code",
        "Description": "description",
        "Quantity": "quantity",
        "InvoiceDate": "invoice_date",
        "UnitPrice": "unit_price",
        "CustomerID": "customer_id",
        "Country": "country",
        "TotalSales": "total_sales",
    }
    df.columns = [c.strip() for c in df.columns]
    df = df.rename(columns={k: v for k, v in rename_map.items() if k in df.columns})
    df.columns = [c.strip() for c in df.columns]
    return df


def prepare_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    df = normalize_df_columns(df)

    required = [c for c, _ in STAGING_COLS]
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise KeyError(
            f"Clean CSV missing required columns: {missing}. Found columns: {list(df.columns)}"
        )

    # Types / cleaning
    df["invoice_date"] = pd.to_datetime(df["invoice_date"], errors="coerce")
    df = df.dropna(subset=["invoice_date"]).copy()

    df["customer_id"] = pd.to_numeric(df["customer_id"], errors="coerce")
    df = df.dropna(subset=["customer_id"]).copy()
    df["customer_id"] = df["customer_id"].astype(int)

    df["quantity"] = pd.to_numeric(df["quantity"], errors="coerce").fillna(0).astype(int)
    df["unit_price"] = pd.to_numeric(df["unit_price"], errors="coerce").fillna(0.0)
    df["total_sales"] = pd.to_numeric(df["total_sales"], errors="coerce").fillna(0.0)

    # Keep only columns we insert (ensures correct order and no surprises)
    df = df[[c for c, _ in STAGING_COLS]].copy()
    return df


# -----------------------------
# Database DDL
# -----------------------------
def ensure_core_tables(conn):
    # staging (create if missing)
    conn.execute(
        text(
            f"""
            IF OBJECT_ID('{SCHEMA}.{STAGING_TABLE}', 'U') IS NULL
            CREATE TABLE {SCHEMA}.{STAGING_TABLE} (
                invoice_no NVARCHAR(50) NULL,
                stock_code NVARCHAR(20) NULL,
                description NVARCHAR(255) NULL,
                quantity INT NULL,
                invoice_date DATETIME NULL,
                unit_price DECIMAL(10,2) NULL,
                customer_id INT NULL,
                country NVARCHAR(50) NULL,
                total_sales DECIMAL(12,2) NULL
            );
            """
        )
    )

    # dimension tables
    conn.execute(
        text(
            f"""
            IF OBJECT_ID('{SCHEMA}.dim_customer', 'U') IS NULL
            CREATE TABLE {SCHEMA}.dim_customer (
                customer_id INT NOT NULL PRIMARY KEY,
                country NVARCHAR(50) NULL
            );
            """
        )
    )

    conn.execute(
        text(
            f"""
            IF OBJECT_ID('{SCHEMA}.dim_product', 'U') IS NULL
            CREATE TABLE {SCHEMA}.dim_product (
                stock_code NVARCHAR(20) NOT NULL PRIMARY KEY,
                description NVARCHAR(255) NULL,
                unit_price DECIMAL(10,2) NULL
            );
            """
        )
    )

    conn.execute(
        text(
            f"""
            IF OBJECT_ID('{SCHEMA}.dim_date', 'U') IS NULL
            CREATE TABLE {SCHEMA}.dim_date (
                date_key DATE NOT NULL PRIMARY KEY,
                year INT NULL,
                month INT NULL,
                day INT NULL
            );
            """
        )
    )

    # fact table (no FKs to avoid "can't drop/clear" headaches while you're iterating)
    conn.execute(
        text(
            f"""
            IF OBJECT_ID('{SCHEMA}.fact_sales', 'U') IS NULL
            CREATE TABLE {SCHEMA}.fact_sales (
                sales_id INT IDENTITY(1,1) PRIMARY KEY,
                date_key DATE NOT NULL,
                customer_id INT NOT NULL,
                stock_code NVARCHAR(20) NOT NULL,
                quantity INT NULL,
                unit_price DECIMAL(10,2) NULL,
                total_sales DECIMAL(12,2) NULL
            );
            """
        )
    )


def get_existing_columns(conn, table_name: str):
    result = conn.execute(
        text(
            """
            SELECT COLUMN_NAME
            FROM INFORMATION_SCHEMA.COLUMNS
            WHERE TABLE_SCHEMA = :schema AND TABLE_NAME = :table
            ORDER BY ORDINAL_POSITION;
            """
        ),
        {"schema": SCHEMA, "table": table_name},
    )
    return [row[0] for row in result.fetchall()]


def ensure_staging_columns(conn):
    existing = set([c.lower() for c in get_existing_columns(conn, STAGING_TABLE)])
    for col_name, col_type in STAGING_COLS:
        if col_name.lower() not in existing:
            logger.info(f"Altering staging table: adding missing column {col_name}")
            conn.execute(text(f"ALTER TABLE {SCHEMA}.{STAGING_TABLE} ADD {col_name} {col_type};"))


def clear_tables(conn):
    # Clear in safe order
    conn.execute(text(f"IF OBJECT_ID('{SCHEMA}.fact_sales','U') IS NOT NULL DELETE FROM {SCHEMA}.fact_sales;"))
    conn.execute(text(f"IF OBJECT_ID('{SCHEMA}.{STAGING_TABLE}','U') IS NOT NULL DELETE FROM {SCHEMA}.{STAGING_TABLE};"))
    conn.execute(text(f"IF OBJECT_ID('{SCHEMA}.dim_date','U') IS NOT NULL DELETE FROM {SCHEMA}.dim_date;"))
    conn.execute(text(f"IF OBJECT_ID('{SCHEMA}.dim_product','U') IS NOT NULL DELETE FROM {SCHEMA}.dim_product;"))
    conn.execute(text(f"IF OBJECT_ID('{SCHEMA}.dim_customer','U') IS NOT NULL DELETE FROM {SCHEMA}.dim_customer;"))


# -----------------------------
# Bulk insert staging
# -----------------------------
def bulk_insert_staging(df: pd.DataFrame):
    df = prepare_dataframe(df)

    cn = pyodbc_conn()
    cn.autocommit = False
    cur = cn.cursor()
    cur.fast_executemany = True

    cols = [c for c, _ in STAGING_COLS]
    columns_sql = ", ".join([f"[{c}]" for c in cols])
    placeholders = ", ".join(["?"] * len(cols))

    insert_sql = f"INSERT INTO {SCHEMA}.{STAGING_TABLE} ({columns_sql}) VALUES ({placeholders})"

    data = list(df.itertuples(index=False, name=None))
    total = len(data)

    logger.info(f"Bulk inserting {total} rows into {SCHEMA}.{STAGING_TABLE}")

    batch_size = 10000
    for start in range(0, total, batch_size):
        batch = data[start : start + batch_size]
        cur.executemany(insert_sql, batch)
        cn.commit()
        logger.info(f"Inserted {min(start + batch_size, total)}/{total} into staging")

    cur.close()
    cn.close()
    logger.info("Staging load complete")


# -----------------------------
# Load dimensions and fact
# -----------------------------
def load_dims_and_fact(conn):
    logger.info("Loading dim_customer (upsert)")
    conn.execute(text(f"""
        MERGE {SCHEMA}.dim_customer AS tgt
        USING (
            SELECT customer_id, MAX(country) AS country
            FROM {SCHEMA}.{STAGING_TABLE}
            WHERE customer_id IS NOT NULL
            GROUP BY customer_id
        ) AS src
        ON tgt.customer_id = src.customer_id
        WHEN MATCHED AND ISNULL(tgt.country,'') <> ISNULL(src.country,'')
            THEN UPDATE SET tgt.country = src.country
        WHEN NOT MATCHED BY TARGET
            THEN INSERT (customer_id, country) VALUES (src.customer_id, src.country);
    """))

    logger.info("Loading dim_product (upsert)")
    conn.execute(text(f"""
        MERGE {SCHEMA}.dim_product AS tgt
        USING (
            SELECT stock_code,
                   MAX(description) AS description,
                   MAX(unit_price) AS unit_price
            FROM {SCHEMA}.{STAGING_TABLE}
            WHERE stock_code IS NOT NULL
            GROUP BY stock_code
        ) AS src
        ON tgt.stock_code = src.stock_code
        WHEN MATCHED AND (
            ISNULL(tgt.description,'') <> ISNULL(src.description,'')
            OR ISNULL(tgt.unit_price,0) <> ISNULL(src.unit_price,0)
        )
            THEN UPDATE SET
                tgt.description = src.description,
                tgt.unit_price = src.unit_price
        WHEN NOT MATCHED BY TARGET
            THEN INSERT (stock_code, description, unit_price)
                 VALUES (src.stock_code, src.description, src.unit_price);
    """))

    logger.info("Loading dim_date (insert only new dates)")
    conn.execute(text(f"""
        INSERT INTO {SCHEMA}.dim_date (date_key, year, month, day)
        SELECT d.date_key, d.[year], d.[month], d.[day]
        FROM (
            SELECT DISTINCT
                CAST(invoice_date AS DATE) AS date_key,
                YEAR(invoice_date) AS [year],
                MONTH(invoice_date) AS [month],
                DAY(invoice_date) AS [day]
            FROM {SCHEMA}.{STAGING_TABLE}
            WHERE invoice_date IS NOT NULL
        ) d
        WHERE NOT EXISTS (
            SELECT 1 FROM {SCHEMA}.dim_date x WHERE x.date_key = d.date_key
        );
    """))

    logger.info("Reloading fact_sales (delete + insert)")
    conn.execute(text(f"DELETE FROM {SCHEMA}.fact_sales;"))

    conn.execute(text(f"""
        INSERT INTO {SCHEMA}.fact_sales (date_key, customer_id, stock_code, quantity, unit_price, total_sales)
        SELECT
            CAST(invoice_date AS DATE) AS date_key,
            customer_id,
            stock_code,
            quantity,
            unit_price,
            total_sales
        FROM {SCHEMA}.{STAGING_TABLE}
        WHERE invoice_date IS NOT NULL
          AND customer_id IS NOT NULL
          AND stock_code IS NOT NULL;
    """))

    logger.info("Dimensions and fact loaded successfully")



# -----------------------------
# Main
# -----------------------------
def main():
    logger.info("Starting Load process")
    logger.info(f"Reading clean file: {CLEAN_FILE}")

    if not CLEAN_FILE.exists():
        raise FileNotFoundError(f"Clean file not found: {CLEAN_FILE}")

    df = pd.read_csv(CLEAN_FILE)
    logger.info(f"Rows loaded from clean file: {len(df)}")

    engine = sqlalchemy_engine()

    # DDL + clear
    with engine.begin() as conn:
        logger.info("Connected to SQL Server")
        ensure_core_tables(conn)
        ensure_staging_columns(conn)
        clear_tables(conn)
        logger.info("Tables ready and cleared")

    # Bulk staging load
    bulk_insert_staging(df)

    # Dim + fact load
    with engine.begin() as conn:
        load_dims_and_fact(conn)

    logger.info("Load process completed successfully")


if __name__ == "__main__":
    try:
        main()
    except Exception:
        logger.exception("Load process failed")
        raise

