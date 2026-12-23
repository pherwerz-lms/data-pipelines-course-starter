"""Does Airflow accept every file in dags? Runs inside the container, where Airflow is."""

import pytest

airflow = pytest.importorskip("airflow", reason="Airflow is only in the container")


def test_every_file_loads():
    from airflow.dag_processing.dagbag import DagBag
    bag = DagBag("dags")
    assert bag.import_errors == {}
    assert "daily_delivery" in bag.dags
    assert all(dag.tags for dag in bag.dags.values())
