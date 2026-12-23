"""One day of the pipeline without an orchestrator: land, then load. Can be run again as often as you like.

    python run_day.py 2026-07-01 2026-07-02
"""

import os
import sys

from pipeline import api, load, shop

SHOP = os.environ.get("SHOP_URL", "postgresql://reader:reader@localhost:5433/delivery")
KEY = os.environ.get("DELIVERIES_API_KEY", "practice-key")


def run_day(day):
    for table in ("customers", "products", "riders"):
        shop.land_table(SHOP, table, day)
        load.load_table(table, day)
    shop.land_orders(SHOP, day)
    api.land_deliveries(day, KEY)
    print(f"{day}: {load.load_orders(day)} orders in the warehouse, {load.load_deliveries(day)} deliveries on this day")


if __name__ == "__main__":
    for word in sys.argv[1:]:
        run_day(word)
