"""Alerts that say what broke, what it affects and what to do."""

import os

import requests

from pipeline.places import HOME

TOLD = HOME / "data" / "told"  # an empty file for each day that has had its alert
URL = os.environ.get("ALERTS_URL", os.environ.get("DELIVERIES_API_URL", "http://localhost:8000") + "/alerts")
WHAT_TO_DO = {
    "land_deliveries": "Is the API up? Runbook, part 1.",
    "check_contract": "The API has changed its records. Runbook, part 2.",
    "load": "A load died. Nothing is half written. Clear the task. Runbook, part 4.",
    "check_raw": "Do not publish by hand. Find the bad rows. Runbook, part 5.",
    "dbt_build": "Open the log and look for the failed test. Runbook, part 5.",
}


def send(**alert):
    requests.post(URL, json=alert, timeout=10).raise_for_status()


def failed(context):
    """The task itself calls this when it has failed for good, after its last retry."""
    task, day = context["ti"].task_id, context.get("ds")
    advice = next((text for name, text in WHAT_TO_DO.items() if task.startswith(name)), "Runbook, part 6.")
    send(level="act now", dag=context["ti"].dag_id, task=task, day=day, problem=str(context.get("exception"))[:300],
         affects=f"The marts do not have {day} yet. The dashboard shows the day before.", what_to_do=advice)
    TOLD.mkdir(parents=True, exist_ok=True)
    (TOLD / str(day)).touch()


def run_failed(context):
    """Airflow calls this when a whole run has failed. A task that was killed from outside could not call for itself."""
    day = f"{context['dag_run'].logical_date:%Y-%m-%d}"
    if (TOLD / day).exists():
        (TOLD / day).unlink()
        return
    send(level="act now", dag=context["dag_run"].dag_id, task=context["ti"].task_id, day=day, problem="The task died without a word. Mostly it was killed from outside.",
         affects=f"The marts do not have {day} yet. The dashboard shows the day before.", what_to_do="Was the memory of the machine full? Runbook, part 4.")
