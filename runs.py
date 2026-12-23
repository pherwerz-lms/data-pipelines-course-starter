"""Shows the runs of a Dag: one line for each day. It asks Airflow's own REST API.

    python runs.py daily_delivery              the newest try of every day
    python runs.py daily_delivery --wait       wait until no run is waiting or running
    python runs.py daily_delivery 2026-07-04   the tasks of one day
"""

import json
import os
import sys
import time
import urllib.error
import urllib.request

AIRFLOW = os.environ.get("AIRFLOW_URL", "http://localhost:8080")
OPEN = {"queued", "running"}


def ask(path, body=None, token=None):
    head = {"Content-Type": "application/json", **({"Authorization": f"Bearer {token}"} if token else {})}
    request = urllib.request.Request(AIRFLOW + path, data=None if body is None else json.dumps(body).encode(), headers=head)
    try:
        with urllib.request.urlopen(request, timeout=30) as answer:
            return json.load(answer)
    except urllib.error.HTTPError as error:
        raise SystemExit(f"Airflow answered {error.code} to {path}: {error.read().decode()[:200]}")
    except OSError as error:
        raise SystemExit(f"Airflow does not answer at {AIRFLOW} ({error}). Is it running? Try: docker compose ps")


def sign_in():
    return ask("/auth/token", {"username": "ada", "password": "practice"})["access_token"]


def all_of(path, name, token):
    found, sign = [], "&" if "?" in path else "?"
    while True:
        part = ask(f"{path}{sign}limit=100&offset={len(found)}", token=token)
        found += part[name]
        if not part[name] or len(found) >= part["total_entries"]:
            return found


def runs(dag, token):
    """The runs of a Dag, oldest day first."""
    found = all_of(f"/api/v2/dags/{dag}/dagRuns", "dag_runs", token)
    return sorted(found, key=lambda run: (run["logical_date"] or run["run_after"], run["dag_run_id"]))


def tasks(dag, run, token):
    found = all_of(f"/api/v2/dags/{dag}/dagRuns/{urllib.request.quote(run['dag_run_id'], safe='')}/taskInstances", "task_instances", token)
    return sorted(found, key=lambda one: (one["start_date"] or "9", one["task_id"], one["map_index"]))


def day_of(run):
    return (run["logical_date"] or run["run_after"])[:10]


def main(words):
    if not words or words[0].startswith("-"):
        print(__doc__)
        return
    dag, day, token = words[0], next((word for word in words[1:] if word[0] != "-"), None), sign_in()
    while "--wait" in words and any(run["state"] in OPEN for run in runs(dag, token)):
        time.sleep(3)
    for run in runs(dag, token):
        done = tasks(dag, run, token) if day in (None, day_of(run)) else []
        if day is None:
            good = sum(one["state"] == "success" for one in done)
            again = sum(max(one["try_number"] - 1, 0) for one in done)
            print(f"{day_of(run)}  {run['state']:8}  {good} of {len(done)} tasks succeeded" + (f", {again} tried again" if again else ""))
        elif day == day_of(run):
            for one in done:
                print(f"{one['task_id'] + (f' [{one['map_index']}]' if one['map_index'] >= 0 else ''):24} {one['state'] or 'none':16} try {one['try_number']}")


if __name__ == "__main__":
    main(sys.argv[1:])
