"""Copies the shop into the warehouse: the customers in full, the orders by watermark.

    python copy_shop.py 2026-07-07        the last day that is complete
"""

import sys
from datetime import datetime, timedelta

import duckdb

from pipeline import shop
from pipeline.places import WAREHOUSE, landing_file

URL = "postgresql://reader:reader@localhost:5433/delivery"


def landed(name, day):
    """The Parquet file of a day, for a query. The date in the name of its folder does not become a column."""
    return f"read_parquet('{landing_file(name, day, f'{name}.parquet').as_posix()}', hive_partitioning = false)"


def main(day):
    print("customers copied:", shop.land_table(URL, "customers", day))
    with duckdb.connect() as db:
        db.execute(f"ATTACH '{WAREHOUSE.as_posix()}' AS warehouse (STORAGE_VERSION 'v1.5.0')")
        db.execute("USE warehouse")
        db.execute("CREATE SCHEMA IF NOT EXISTS raw")
        db.execute(f"CREATE OR REPLACE TABLE raw.customers AS FROM {landed('customers', day)}")
        db.execute("CREATE TABLE IF NOT EXISTS raw.orders (id VARCHAR, cust_id VARCHAR, rider_id VARCHAR, created VARCHAR, status VARCHAR, fee VARCHAR, updated VARCHAR)")

        watermark = db.execute("SELECT max(updated) FROM raw.orders").fetchone()[0]
        since = datetime.fromisoformat(watermark) - timedelta(days=shop.OVERLAP) if watermark else datetime(2026, 1, 1)
        print("watermark:", watermark, "- reading since:", since)

        orders, _ = shop.land_orders(URL, day, since)
        print("orders copied:", orders)
        db.execute(f"DELETE FROM raw.orders WHERE id IN (SELECT id FROM {landed('orders', day)})")
        db.execute(f"INSERT INTO raw.orders FROM {landed('orders', day)}")
        print("orders in the warehouse:", db.execute("SELECT count(*) FROM raw.orders").fetchone()[0])


if __name__ == "__main__":
    main(sys.argv[1])
