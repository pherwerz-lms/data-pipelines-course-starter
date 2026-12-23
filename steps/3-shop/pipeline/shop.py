"""The database of the shop: read it gently, and land what was read as Parquet."""

from datetime import date, timedelta

import duckdb
import psycopg

from pipeline.places import finish, landing_file

OVERLAP = 3  # days that are read again, for rows that were committed late
CHANGED = "SELECT * FROM orders WHERE updated >= %(since)s AND updated < %(until)s"
LINES = "SELECT lines.* FROM order_lines AS lines JOIN orders ON orders.id = lines.order_id WHERE orders.updated >= %(since)s AND orders.updated < %(until)s"


def copy_out(url, query, values, name, day):
    """Runs a query with COPY, and lands the rows as text in a Parquet file. Returns how many."""
    path = landing_file(name, day, f"{name}.parquet")
    text, part = path.with_suffix(".csv"), path.with_suffix(".part")
    with psycopg.connect(url, options="-c statement_timeout=60000") as shop, shop.cursor() as cursor, open(text, "wb") as file:
        with cursor.copy(f"COPY ({query}) TO STDOUT (FORMAT csv, HEADER)", values) as rows:
            for block in rows:
                file.write(block)
    with duckdb.connect() as db:
        db.execute(f"COPY (FROM read_csv('{text.as_posix()}', header = true, all_varchar = true, hive_partitioning = false)) TO '{part.as_posix()}' (FORMAT parquet)")
        count = db.execute(f"SELECT count(*) FROM read_parquet('{part.as_posix()}')").fetchone()[0]
    text.unlink()
    finish(part, path)
    return count


def land_table(url, table, day):
    """A small table, in full."""
    return copy_out(url, f"SELECT * FROM {table}", None, table, day)


def land_orders(url, day, since=None):
    """Orders that changed until the end of a day, with their lines. Without since: from three days before the day."""
    until = date.fromisoformat(day) + timedelta(days=1)
    values = {"since": since or until - timedelta(days=1 + OVERLAP), "until": until}
    return copy_out(url, CHANGED, values, "orders", day), copy_out(url, LINES, values, "order_lines", day)
