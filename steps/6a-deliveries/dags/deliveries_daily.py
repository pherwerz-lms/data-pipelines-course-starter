"""Every night: the deliveries of the day that has just ended."""

import pendulum
from airflow.sdk import Connection, CronDataIntervalTimetable, dag, task

from pipeline import api, load


@dag(
    schedule=CronDataIntervalTimetable("0 0 * * *", timezone="UTC"),
    start_date=pendulum.datetime(2026, 7, 1, tz="UTC"),
    end_date=pendulum.datetime(2026, 7, 21, tz="UTC"),
    max_active_runs=2,
    tags=["course"],
)
def deliveries_daily():
    @task
    def land_deliveries(ds=None):
        return api.land_deliveries(ds, Connection.get("deliveries_api").password)

    @task(pool="duckdb")
    def load_deliveries(ds=None):
        return load.load_deliveries(ds)

    land_deliveries() >> load_deliveries()


deliveries_daily()
