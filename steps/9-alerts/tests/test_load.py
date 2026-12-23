"""Does a load do its work, and is it safe to run it twice? Needs no database server and no API."""

import json

import duckdb
import pytest

from pipeline import load, places

DAY = "2026-07-01"


def record(number, km=4.5):
    return {"delivery_id": f"D{number}", "order_id": f"O{number}", "rider": {"id": "R1", "vehicle": "van"},
            "times": {"picked_up": f"{DAY}T10:00:00", "delivered": f"{DAY}T10:20:00"}, "distance_km": km,
            "stops": [{"kind": "pickup", "area": "Yaba"}, {"kind": "dropoff", "area": "Lekki"}], "rating": None}


@pytest.fixture
def land(tmp_path, monkeypatch):
    """An empty landing folder and an empty warehouse. Gives a function that lands records."""
    monkeypatch.setattr(places, "LANDING", tmp_path / "landing")
    monkeypatch.setattr(load, "WAREHOUSE", tmp_path / "warehouse.duckdb")

    def write(*records):
        places.landing_file("deliveries", DAY, "deliveries.jsonl").write_text("".join(json.dumps(one) + "\n" for one in records))
    return write


def rows():
    with duckdb.connect(load.WAREHOUSE, read_only=True) as db:
        return db.execute("SELECT delivery_id, distance_km, from_area, to_area FROM raw.deliveries ORDER BY ALL").fetchall()


def test_a_record_becomes_a_flat_row(land):
    land(record(1))
    assert load.load_deliveries(DAY) == 1
    assert rows() == [("D1", "4.5", "Yaba", "Lekki")]


def test_twice_is_the_same_as_once(land):
    land(record(1), record(2))
    load.load_deliveries(DAY)
    once = rows()
    load.load_deliveries(DAY)
    assert rows() == once


def test_a_record_that_was_sent_twice_is_kept_once(land):
    land(record(1), record(2), record(1))
    assert load.load_deliveries(DAY) == 2


def test_a_load_that_dies_changes_nothing(land, monkeypatch):
    land(record(1))
    load.load_deliveries(DAY)

    def die():
        raise KeyboardInterrupt

    monkeypatch.setattr(load, "halfway", die)
    land(record(2), record(3))
    with pytest.raises(KeyboardInterrupt):
        load.load_deliveries(DAY)
    assert [row[0] for row in rows()] == ["D1"]
