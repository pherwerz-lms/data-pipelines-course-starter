"""From the landing folder into the schema raw of the warehouse. Every load can be run again."""

from contextlib import contextmanager

import duckdb

from pipeline.places import WAREHOUSE, landing_file
from practice import halfway

FLAT = """
    SELECT delivery_id, order_id, rider.id AS rider_id, times.picked_up AS picked_up_at, times.delivered AS delivered_at,
           distance_km, stops[1].area AS from_area, stops[2].area AS to_area, rating
    FROM read_json('{file}', format = 'newline_delimited', columns = {{
        delivery_id: 'VARCHAR', order_id: 'VARCHAR', rider: 'STRUCT(id VARCHAR, vehicle VARCHAR)',
        times: 'STRUCT(picked_up VARCHAR, delivered VARCHAR)', distance_km: 'VARCHAR',
        stops: 'STRUCT(kind VARCHAR, area VARCHAR)[]', rating: 'VARCHAR'}})
"""


@contextmanager
def warehouse():
    """The warehouse, in one transaction: all of the work is kept, or none of it."""
    WAREHOUSE.parent.mkdir(parents=True, exist_ok=True)
    db = duckdb.connect()
    # dbt 2.0 has DuckDB 1.5 inside, so the file is kept in the format that both can read.
    db.execute(f"ATTACH '{WAREHOUSE.as_posix()}' AS warehouse (STORAGE_VERSION 'v1.5.0')")
    db.execute("USE warehouse")
    db.execute("BEGIN")
    try:
        db.execute("CREATE SCHEMA IF NOT EXISTS raw")
        yield db
        db.execute("COMMIT")
    finally:
        db.close()  # without COMMIT, everything since BEGIN is gone


def landed(name, day):
    """The Parquet file of a day, for a query. The date in the name of its folder does not become a column."""
    return f"read_parquet('{landing_file(name, day, f'{name}.parquet').as_posix()}', hive_partitioning = false)"


def count(db, table):
    return db.execute(f"SELECT count(*) FROM {table}").fetchone()[0]


def load_table(table, day):
    """A small table that was copied in full: the new copy takes the place of the old one."""
    with warehouse() as db:
        db.execute(f"CREATE OR REPLACE TABLE raw.{table} AS FROM {landed(table, day)}")
        return count(db, f"raw.{table}")


def load_orders(day):
    """Upsert. The newest version of each order stays, whatever the order of the runs."""
    orders, lines = landed("orders", day), landed("order_lines", day)
    with warehouse() as db:
        db.execute(f"CREATE TABLE IF NOT EXISTS raw.orders AS FROM {orders} LIMIT 0")
        db.execute(f"CREATE TABLE IF NOT EXISTS raw.order_lines AS FROM {lines} LIMIT 0")
        db.execute(f"""
            CREATE TEMP TABLE fresh AS
            SELECT new.* FROM {orders} AS new LEFT JOIN raw.orders AS old ON old.id = new.id
            WHERE old.id IS NULL OR new.updated >= old.updated
            QUALIFY row_number() OVER (PARTITION BY new.id ORDER BY new.updated DESC) = 1
        """)
        db.execute("DELETE FROM raw.order_lines WHERE order_id IN (SELECT id FROM fresh)")
        db.execute("DELETE FROM raw.orders WHERE id IN (SELECT id FROM fresh)")
        halfway()
        db.execute("INSERT INTO raw.orders BY NAME SELECT * FROM fresh")
        db.execute(f"INSERT INTO raw.order_lines BY NAME SELECT * FROM {lines} WHERE order_id IN (SELECT id FROM fresh)")
        return count(db, "raw.orders")


def load_deliveries(day):
    """Replace a day. A record that was sent twice is kept once."""
    file = landing_file("deliveries", day, "deliveries.jsonl").as_posix()
    with warehouse() as db:
        db.execute(f"CREATE TABLE IF NOT EXISTS raw.deliveries AS SELECT *, DATE '{day}' AS load_date FROM ({FLAT.format(file=file)}) LIMIT 0")
        db.execute("DELETE FROM raw.deliveries WHERE load_date = ?", [day])
        halfway()
        db.execute(f"""
            INSERT INTO raw.deliveries BY NAME
            SELECT *, DATE '{day}' AS load_date FROM ({FLAT.format(file=file)})
            QUALIFY row_number() OVER (PARTITION BY delivery_id ORDER BY delivered_at DESC) = 1
        """)
        return db.execute("SELECT count(*) FROM raw.deliveries WHERE load_date = ?", [day]).fetchone()[0]


def publish():
    """Swaps the checked tables in, all in one step. Readers use the schema marts and never see a half."""
    with warehouse() as db:
        db.execute("CREATE SCHEMA IF NOT EXISTS marts")
        names = [name for (name,) in db.execute("SELECT table_name FROM duckdb_tables() WHERE database_name = 'warehouse' AND schema_name = 'analytics' AND (table_name LIKE 'mart_%' OR table_name LIKE 'dim_%' OR table_name LIKE 'fct_%') ORDER BY table_name").fetchall()]
        for name in names:
            db.execute(f"CREATE OR REPLACE TABLE marts.{name} AS FROM analytics.{name}")
        return names
