"""Compares your marts with what they should be, and collects the files of the hand-in.

    python check.py            the totals of every day until yesterday, expected and yours
    python check.py twice 2026-07-05    remember the totals, and after you ran that day again compare them
    python check.py collect    write the folder handin, for the project

It reads data/warehouse.duckdb and Airflow's REST API. It changes nothing except the folder handin.
"""

import hashlib
import json
import sys
import time
from pathlib import Path

import duckdb

import runs
from use_step import files_until
from world import HERE, ask

DAG = "daily_delivery"
WAREHOUSE = HERE / "data" / "warehouse.duckdb"
EXPECTED = json.loads((HERE / "expected.json").read_text(encoding="utf-8"))
MARTS = {
    "orders": "SELECT order_date::text, sum(order_count)::int FROM marts.mart_daily_area_sales GROUP BY ALL",
    "net_sales": "SELECT order_date::text, sum(net_sales)::decimal(18, 2)::text FROM marts.mart_daily_area_sales GROUP BY ALL",
    "deliveries": "SELECT delivery_date::text, sum(delivery_count)::int FROM marts.mart_daily_deliveries GROUP BY ALL",
    "payments": "SELECT payment_date::text, sum(payment_count)::int FROM marts.mart_daily_payments GROUP BY ALL",
    "paid": "SELECT payment_date::text, sum(paid_amount)::decimal(18, 2)::text FROM marts.mart_daily_payments GROUP BY ALL",
}
PLACES = ["dags/*.py", "pipeline/*.py", "contracts/*.json", "dbt/models/**/*payments*.sql", "dbt/models/**/_marts.yml", "tests/*.py"]
PAGES = ["README.md", "RUNBOOK.md", "INCIDENT.md"]


def warehouse():
    """Opens the file for reading. Waits up to two minutes if a task of the pipeline is writing just now."""
    if not WAREHOUSE.exists():
        raise SystemExit("There is no data/warehouse.duckdb yet. Run the pipeline first.")
    for _ in range(60):
        try:
            return duckdb.connect(WAREHOUSE, read_only=True)
        except duckdb.IOException:
            time.sleep(2)
    raise SystemExit("Another program holds data/warehouse.duckdb. Is a duckdb command line open?")


def expected():
    """The present day of the practice world, and what the marts should hold on this morning."""
    today = ask("/health")["today"]
    return today, EXPECTED["totals"][today]


def totals():
    """What the marts say, for each day. A mart that is not there has no days."""
    found = {}
    with warehouse() as db:
        for name, query in MARTS.items():
            try:
                rows = db.execute(query).fetchall()
            except duckdb.CatalogException:
                continue
            for day, value in rows:
                found.setdefault(str(day), {})[name] = value
    return found


def compare(right, mine, wanted):
    """Prints a line for each day, and returns how many days are right."""
    good = 0
    print(f"{'day':10}  " + "  ".join(f"{name:>12}" for name in wanted))
    for day, values in right.items():
        got = mine.get(day)
        if got is None:
            print(f"{day}  nothing yet")
            continue
        wrong = [name for name in wanted if got.get(name) != values[name]]
        good += not wrong
        print(f"{day}  " + "  ".join(f"{str(got.get(name, '-')):>12}" for name in wanted) + ("  right" if not wrong else "  WRONG"))
        for name in wrong:
            print(f"{'':10}  {name} should be {values[name]}")
    for day in sorted(set(mine) - set(right)):
        print(f"{day}  should not be there")
    more = len(set(mine) - set(right))
    print(f"{good} of {len(right)} days are right" + (f", and {more} days are too many" if more else ""))
    return good


def set_aside():
    """How many payments lie in the quarantine table, by reason."""
    with warehouse() as db:
        try:
            return dict(db.execute("SELECT reason, count(*) FROM raw.payments_set_aside GROUP BY ALL ORDER BY ALL").fetchall())
        except duckdb.Error:
            return {}


def text(path):
    return path.read_bytes().replace(b"\r\n", b"\n")


def as_supplied(path):
    """Is this file still the one that the course gave out? Then the reviewers know it already."""
    name = path.relative_to(HERE)
    if name.as_posix() == "pipeline/places.py":
        return True
    given = files_until("9").get(name)
    return bool(given) and text(given) == text(path)


def collect():
    today, _ = expected()
    out = HERE / "handin"
    out.mkdir(exist_ok=True)
    for old in out.rglob("*"):
        if old.is_file():
            old.unlink()
    files = [HERE / page for page in PAGES] + [path for place in PLACES for path in sorted(HERE.glob(place)) if path.name != "__init__.py"]
    left_out = [path.relative_to(HERE).as_posix() for path in files if path.exists() and as_supplied(path)]
    files = [path for path in files if path.exists() and not as_supplied(path)]
    prints = {}
    for path in files:
        data = text(path)
        name = path.relative_to(HERE).as_posix().replace("dbt/models/", "models/")
        (out / name).parent.mkdir(parents=True, exist_ok=True)
        (out / name).write_bytes(data)
        prints[name] = hashlib.sha256(data).hexdigest()
    token, done = runs.sign_in(), []
    for run in runs.runs(DAG, token):
        tasks = [{"task": one["task_id"], "map_index": one["map_index"], "state": one["state"], "tries": one["try_number"]} for one in runs.tasks(DAG, run, token)]
        done.append({"day": runs.day_of(run), "run": run["dag_run_id"], "type": run["run_type"], "state": run["state"], "tasks": tasks})
    alerts = ask("/alerts")
    memory = HERE / "data" / "twice.json"
    results = {"today": today, "totals": totals(), "set_aside": set_aside(), "runs": done, "twice": json.loads(memory.read_text(encoding="utf-8")) if memory.exists() else [], "files": prints, "as_supplied": left_out}
    (out / "results.json").write_text(json.dumps(results, indent=1) + "\n", encoding="utf-8")
    (out / "alerts.json").write_text(json.dumps(alerts, indent=1) + "\n", encoding="utf-8")
    count = sum(1 for path in out.rglob("*") if path.is_file())
    print(f"handin has {count} files, {len(done)} runs and {len(alerts)} alerts")
    if left_out:
        print("left out, because they are as the course supplied them:", ", ".join(left_out))
    if count > 20:
        print("The project takes at most 20 files. Put small helpers together, and collect again.")
    for page in PAGES:
        if not (HERE / page).exists():
            print(f"{page} is missing")


def twice(day):
    """Two calls: the first remembers the raw rows and the totals, the second compares."""
    memory = HERE / "data" / "twice.json"
    known = json.loads(memory.read_text(encoding="utf-8")) if memory.exists() else []
    with warehouse() as db:
        names = [name for (name,) in db.execute("SELECT table_name FROM duckdb_tables() WHERE schema_name = 'raw' ORDER BY 1").fetchall()]
        rows = {name: db.execute(f"SELECT count(*) FROM raw.{name}").fetchone()[0] for name in names}
    token = runs.sign_in()
    ran = [run for run in runs.runs(DAG, token) if runs.day_of(run) == day]
    if not ran:
        raise SystemExit(f"There is no run for {day}.")
    now = {"day": day, "finished": max(run["end_date"] or "" for run in ran), "rows": rows, "totals": totals().get(day, {})}
    before = next((one for one in known if one["day"] == day and "same" not in one), None)
    if before is None:
        memory.write_text(json.dumps([one for one in known if one["day"] != day] + [now]), encoding="utf-8")
        print(f"remembered {day}. Now run this day again, and call this once more")
        return
    if now["finished"] <= before["finished"]:
        raise SystemExit(f"{day} has not run again since you called this the first time.")
    before |= {"finished_again": now["finished"], "same": now["rows"] == before["rows"] and now["totals"] == before["totals"]}
    memory.write_text(json.dumps(known), encoding="utf-8")
    print("the second run changed nothing" if before["same"] else f"NOT the same. Before: {before['rows']} {before['totals']}. Now: {now['rows']} {now['totals']}")


def main(words):
    if not words:
        today, right = expected()
        mine = totals()
        wanted = [name for name in MARTS if any(name in day for day in mine.values())]
        if not wanted:
            raise SystemExit("The marts are empty. Nothing was published yet.")
        compare(right, mine, wanted)
        missing = [name for name in MARTS if name not in wanted]
        if missing:
            print("no mart yet for:", ", ".join(missing))
        if set_aside():
            print("set aside:", set_aside())
    elif words == ["collect"]:
        collect()
    elif words[0] == "twice" and len(words) == 2:
        twice(words[1])
    else:
        print(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
