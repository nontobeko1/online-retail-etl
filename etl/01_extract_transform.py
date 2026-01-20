import pandas as pd
from pathlib import Path
from logger import get_logger

logger = get_logger()

# Always resolve paths relative to this file
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"

try:
    logger.info("Starting Extract & Transform process")

    input_file = DATA_DIR / "online_retail.csv"
    output_file = DATA_DIR / "online_retail_clean.csv"

    logger.info(f"Reading source file: {input_file}")

    df = pd.read_csv(input_file)
    logger.info(f"Raw rows loaded: {len(df)}")

    # Remove cancelled invoices
    df = df[~df["InvoiceNo"].astype(str).str.startswith("C")]

    # Drop rows without customers
    df = df.dropna(subset=["CustomerID"])

    df["CustomerID"] = df["CustomerID"].astype(int)
    df["InvoiceDate"] = pd.to_datetime(df["InvoiceDate"])

    # Keep only valid sales
    df = df[(df["Quantity"] > 0) & (df["UnitPrice"] > 0)]

    df["TotalSales"] = df["Quantity"] * df["UnitPrice"]

    df.to_csv(output_file, index=False)

    logger.info(f"Clean rows saved: {len(df)}")
    logger.info("Extract & Transform completed successfully")

except Exception:
    logger.exception("Extract & Transform failed")
    raise
