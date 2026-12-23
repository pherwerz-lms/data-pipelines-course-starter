"""Breaks the practice world on purpose, one thing at a time. The fault script of the course.

For the practices:

    python faults.py                       which faults are on?
    python faults.py on busy               the API answers 429 to the next three requests
    python faults.py on down               the API answers 503 to everything
    python faults.py on kill               a load dies when it is halfway done
    python faults.py on bad-lines          14 order lines of the newest day have a quantity below zero
    python faults.py on bad-status         6 orders of the newest day have a status that nobody knows
    python faults.py on text-distance      the API sends the distance of the newest day as text
    python faults.py off                   all is well again (the same as moving the world to the same day)

For the project, from the morning of 15 July on:

    python faults.py next                  one more day passes, and something goes wrong in it
    python faults.py repair                the other side repairs what is theirs to repair
"""

import json
import sys
from datetime import date, timedelta
from pathlib import Path

from world import CLEAN, HERE, ask, move, sql

KILL = HERE / "inbox" / ".kill"
SCENES = HERE / "inbox" / ".project.json"
BANK = HERE / "sources" / "payments"


def today():
    return ask("/health")["today"]


def newest():
    return str(date.fromisoformat(today()) - timedelta(days=1))


def off():
    KILL.unlink(missing_ok=True)
    move(today())


def on(name):
    day = newest()
    if name == "busy":
        ask("/practice", {"busy": 3})
    elif name == "down":
        ask("/practice", {"down": True})
    elif name == "kill":
        KILL.write_text("")
    elif name == "bad-lines":
        sql(f"UPDATE order_lines SET qty = -qty WHERE (order_id, line) IN (SELECT order_id, line FROM order_lines JOIN orders ON id = order_id WHERE created::date = '{day}' ORDER BY md5(order_id || line) LIMIT 14)")
    elif name == "bad-status":
        sql(f"UPDATE orders SET status = 'lost' WHERE id IN (SELECT id FROM orders WHERE created::date = '{day}' AND status = 'delivered' ORDER BY md5(id) LIMIT 6)")
    elif name == "text-distance":
        ask("/practice", {"distance": "text", "distance_from": day})
    else:
        raise SystemExit(f"There is no fault called {name}. python faults.py --help shows them.")
    print(f"on: {name}")


# ---- the five days of the project. What is wrong is not printed: finding it is the work.

def scene(day):
    """What the world looks like on the morning after this day, before and after the repair."""
    return {
        "2026-07-15": (dict(down=True), dict(twice="2026-07-15"), "The API team: \"Sorry, we were down. We are back.\""),
        "2026-07-16": (dict(late=True), {}, "The bank: \"Yesterday's file was late. It is in your inbox now.\""),
        "2026-07-17": (dict(distance="renamed"), dict(distance="renamed"), "The API team: \"The field has a better name now. It will stay like this.\""),
        "2026-07-18": (dict(distance="renamed", kill=True), dict(distance="renamed"), "The platform team: \"The machine was out of memory and stopped programs. It has more now.\""),
        "2026-07-19": (dict(distance="renamed", bad=True), dict(distance="renamed", bad=True), "The bank: \"We cannot send this file again. Please use what is right in it.\""),
    }[day]


def play(day, repaired):
    settings = dict(scene(day)[1 if repaired else 0])
    late, kill, bad = (settings.pop(name, False) for name in ("late", "kill", "bad"))
    if "distance" in settings:
        settings["distance_from"] = "2026-07-17"
    move(str(date.fromisoformat(day) + timedelta(days=1)), **{**CLEAN, **settings})
    if late:
        (HERE / "inbox" / f"payments_{day}.csv").unlink()
    if bad:
        (HERE / "inbox" / f"payments_{day}.csv").write_bytes((BANK / f"bad_payments_{day}.csv").read_bytes())
    KILL.unlink(missing_ok=True)
    if kill:
        KILL.write_text("")
    SCENES.write_text(json.dumps({"day": day, "repaired": repaired}), encoding="utf-8")


def state():
    return json.loads(SCENES.read_text(encoding="utf-8")) if SCENES.exists() else {}


def following():
    before = state()
    if before and not before["repaired"]:
        raise SystemExit(f"The fault of {before['day']} is not repaired yet. Find it first, and then: python faults.py repair")
    day = str(date.fromisoformat(before["day"]) + timedelta(days=1)) if before else "2026-07-15"
    if day > "2026-07-19":
        raise SystemExit("There are no more faults. Run: python check.py")
    if not before and today() != "2026-07-15":
        raise SystemExit("The five days begin on the morning of 15 July. First: python world.py today 2026-07-15, and the backfill.")
    play(day, repaired=False)
    print(f"{day} is over, and something went wrong. Today is {today()}. Run your pipeline for {day}.")


def repair():
    before = state()
    if not before:
        raise SystemExit("Nothing to repair. The project's faults begin with: python faults.py next")
    play(before["day"], repaired=True)
    print(scene(before["day"])[2])


def main(words):
    if not words:
        print("today is", today())
        print("a load will be killed" if KILL.exists() else "no load will be killed")
        print("the project's faults:", state() or "not begun")
    elif words[0] == "on" and len(words) == 2:
        on(words[1])
    elif words == ["off"]:
        off()
        print("all is well")
    elif words == ["next"]:
        following()
    elif words == ["repair"]:
        repair()
    else:
        print(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
