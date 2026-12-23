"""Every night: take the day from the shop and from the delivery API, load it, build the tables, publish them."""

from datetime import timedelta

import pendulum
from airflow.sdk import Asset, Connection, CronDataIntervalTimetable, dag, task

from pipeline import api, checks, contract, load, shop

SMALL_TABLES = ["customers", "products", "riders"]
MARTS = Asset("x-warehouse://marts")


@dag(
    schedule=CronDataIntervalTimetable("0 0 * * *", timezone="UTC"),
    start_date=pendulum.datetime(2026, 7, 1, tz="UTC"),
    end_date=pendulum.datetime(2026, 7, 21, tz="UTC"),
    default_args={"retries": 2, "retry_delay": timedelta(seconds=10), "execution_timeout": timedelta(minutes=10)},
    max_active_runs=2,
    tags=["course"],
)
def daily_delivery():
    @task
    def land_table(table, ds=None):
        return shop.land_table(Connection.get("delivery_db").get_uri(), table, ds)

    @task
    def land_orders(ds=None):
        return shop.land_orders(Connection.get("delivery_db").get_uri(), ds)

    @task
    def land_deliveries(ds=None):
        return api.land_deliveries(ds, Connection.get("deliveries_api").password)

    @task(retries=0)
    def check_contract(ds=None):
        return contract.check_deliveries(ds)

    @task(pool="duckdb")
    def load_table(table, ds=None):
        return load.load_table(table, ds)

    @task(pool="duckdb")
    def load_orders(ds=None):
        return load.load_orders(ds)

    @task(pool="duckdb")
    def load_deliveries(ds=None):
        return load.load_deliveries(ds)

    @task(pool="duckdb", retries=0)
    def check_raw(ds=None):
        checks.check_raw(ds)

    @task.bash(pool="duckdb", retries=0, cwd="/opt/airflow/work/dbt", append_env=True)
    def dbt_build():
        return "dbt build --target-path /tmp/dbt-target --log-path /tmp/dbt-logs"

    @task(pool="duckdb", outlets=[MARTS])
    def publish():
        return load.publish()

    checked = check_raw()
    land_table.expand(table=SMALL_TABLES) >> load_table.expand(table=SMALL_TABLES) >> checked
    land_orders() >> load_orders() >> checked
    land_deliveries() >> check_contract() >> load_deliveries() >> checked
    checked >> dbt_build() >> publish()


daily_delivery()
