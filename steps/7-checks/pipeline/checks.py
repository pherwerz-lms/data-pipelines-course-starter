"""Checks at the door: is what was loaded complete, and can it be right?

A check is a query that finds bad rows. No rows: all is well.
"""

from datetime import date, timedelta

import duckdb

from pipeline.load import landed
from pipeline.places import WAREHOUSE, landing_file


class CheckFailed(Exception):
    """The data is wrong. Trying again does not help."""


def none_of(db, name, query, values=None):
    rows = db.execute(query, values).fetchall()
    if rows:
        raise CheckFailed(f"{name}: {len(rows)} rows, for example {rows[0]}")
    print(f"{name}: none")


def volume(db, name, query, day, tolerance=0.4):
    """Compares the rows of a day with the average of the seven days before. query gives (day, rows)."""
    counts, today = dict(db.execute(query).fetchall()), date.fromisoformat(day)
    before = [counts[one] for back in range(1, 8) if (one := str(today - timedelta(days=back))) in counts]
    found = counts.get(day, 0)
    if len(before) < 3:
        print(f"{name}: {found} rows, too few days to compare")
        return
    usual = round(sum(before) / len(before))
    if abs(found - usual) > usual * tolerance:
        raise CheckFailed(f"{name}: {found} rows on {day}, and {usual} is usual")
    print(f"{name}: {found} rows, {usual} is usual")


def check_raw(day):
    orders, deliveries = landed("orders", day), landing_file("deliveries", day, "deliveries.jsonl").as_posix()
    with duckdb.connect(WAREHOUSE, read_only=True) as db:
        none_of(db, "order lines with a quantity below 1", "SELECT order_id, line, qty FROM raw.order_lines WHERE qty::int < 1 ORDER BY ALL")
        none_of(db, "orders without lines", "SELECT id FROM raw.orders WHERE id NOT IN (SELECT order_id FROM raw.order_lines) ORDER BY ALL")
        none_of(db, "orders landed and not loaded", f"SELECT id FROM {orders} EXCEPT SELECT id FROM raw.orders ORDER BY ALL")
        none_of(db, "deliveries landed and not loaded", f"SELECT delivery_id FROM read_json('{deliveries}', format = 'newline_delimited') EXCEPT SELECT delivery_id FROM raw.deliveries WHERE load_date = '{day}' ORDER BY ALL")
        volume(db, "orders", "SELECT created[:10], count(*) FROM raw.orders GROUP BY ALL", day)
        volume(db, "deliveries", "SELECT load_date::text, count(*) FROM raw.deliveries GROUP BY ALL", day)
