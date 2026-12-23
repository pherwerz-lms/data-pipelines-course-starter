"""Three tasks, started by hand: land the deliveries of 7 July, load them, count them."""

import duckdb
from airflow.sdk import Connection, dag, task

from pipeline import api, load
from pipeline.places import WAREHOUSE

DAY = "2026-07-07"


@dag(schedule=None, tags=["course"])
def first_delivery():
    @task
    def land():
        return api.land_deliveries(DAY, Connection.get("deliveries_api").password)

    @task(pool="duckdb")
    def load_day():
        return load.load_deliveries(DAY)

    @task(pool="duckdb")
    def longest_way():
        with duckdb.connect(WAREHOUSE, read_only=True) as db:
            longest = db.execute("SELECT max(distance_km::decimal(6, 1)) FROM raw.deliveries WHERE load_date = ?", [DAY]).fetchone()[0]
        print(f"the longest way on {DAY} was {longest} km")

    land() >> load_day() >> longest_way()


first_delivery()
