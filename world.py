"""Moves the practice world to a day. The replay script of the course.

    python world.py                    which day is it?
    python world.py today 2026-07-09   it is the morning of 9 July: everything before that day has happened

It changes the company's database, the API and the folder inbox, where the bank leaves its files.
It repairs every fault too. It does not touch your own work: not the folder data, not Airflow.
You can move to any day from 2026-07-02 to 2026-07-21, forward and back, as often as you like.
"""

import json
import os
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
API = os.environ.get("DELIVERIES_API_URL", "http://localhost:8000")
CLEAN = {"down": False, "busy": 0, "twice": "", "distance": "", "distance_from": ""}


def ask(path, body=None):
    data = None if body is None else json.dumps(body).encode()
    try:
        with urllib.request.urlopen(urllib.request.Request(API + path, data=data), timeout=10) as answer:
            return json.load(answer)
    except (urllib.error.URLError, OSError) as error:
        raise SystemExit(f"The practice API does not answer at {API} ({error}). Is the stack running? Try: docker compose up -d --wait")


def sql(text):
    done = subprocess.run(["docker", "compose", "exec", "-T", "db", "psql", "-qAt", "-v", "ON_ERROR_STOP=1", "-U", "postgres", "-d", "delivery", "-c", text],
                          cwd=HERE, capture_output=True, text=True)
    if done.returncode:
        raise SystemExit(f"The database said: {done.stderr.strip()}")
    return done.stdout.strip()


def fill_inbox(today):
    inbox = HERE / "inbox"
    inbox.mkdir(exist_ok=True)
    for old in inbox.glob("payments_*.csv"):
        old.unlink()
    for path in sorted((HERE / "sources/payments").glob("payments_*.csv")):
        if path.stem[-10:] < today:
            shutil.copyfile(path, inbox / path.name)


def move(today, **faults):
    sql(f"CALL replay.move_to('{today}')")
    ask("/practice", {**CLEAN, "today": today, **faults})
    fill_inbox(today)


def main(words):
    if not words:
        print("today is", ask("/health")["today"])
    elif len(words) == 2 and words[0] == "today":
        try:
            day = date.fromisoformat(words[1])
        except ValueError:
            raise SystemExit(f"{words[1]} is not a day like 2026-07-09.")
        if not date(2026, 7, 2) <= day <= date(2026, 7, 21):
            raise SystemExit("The practice world has the days from 2026-07-02 to 2026-07-21.")
        move(str(day))
        print(f"today is {day}: {sql('SELECT count(*) FROM orders')} orders, {len(list((HERE / 'inbox').glob('payments_*.csv')))} payment files in inbox")
    else:
        print(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
