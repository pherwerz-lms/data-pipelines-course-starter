"""The practice API of the delivery company. Only Python's standard library.

    GET  /health                                     is it there, and which day is it?
    GET  /deliveries?date=2026-07-01&limit=50        the deliveries of a day, page by page (needs the header X-Api-Key)
    GET  /alerts    POST /alerts    DELETE /alerts   a catcher for the alerts of module 9
    POST /practice                                   used by world.py and faults.py

It answers from deliveries.csv, and it knows only what happened before "today".
"""

import base64
import binascii
import csv
import json
import os
import re
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

HERE = Path(__file__).resolve().parent
STATE = Path(os.environ.get("STATE_FOLDER", "/state"))
KEY = os.environ.get("DELIVERIES_API_KEY", "practice-key")
FRESH = {"today": "2026-07-08", "down": False, "busy": 0, "twice": "", "distance": "", "distance_from": ""}
LOCK = threading.Lock()

with open(HERE / "deliveries.csv", encoding="utf-8", newline="") as file:
    ROWS = list(csv.DictReader(file))


def load(name, empty):
    try:
        return json.loads((STATE / name).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return empty


def save(name, value):
    (STATE / name).write_text(json.dumps(value), encoding="utf-8")


def record(row, state):
    day = row["delivered"][:10]
    km = float(row["km"])
    distance = {"distance_km": km}
    if state["distance"] and day >= state["distance_from"]:
        distance = {"distance": km} if state["distance"] == "renamed" else {"distance_km": f"{km} km"}
    return {
        "delivery_id": row["delivery_id"],
        "order_id": row["order_id"],
        "rider": {"id": row["rider_id"], "vehicle": row["vehicle"]},
        "times": {"picked_up": row["picked_up"].replace(" ", "T"), "delivered": row["delivered"].replace(" ", "T")},
        **distance,
        "stops": [{"kind": "pickup", "area": row["from_area"]}, {"kind": "dropoff", "area": row["to_area"]}],
        "rating": int(row["rating"]) if row["rating"] else None,
    }


def pack(place, again=False):
    return base64.urlsafe_b64encode(f"{'again' if again else 'after'}:{place}".encode()).decode().rstrip("=")


def unpack(cursor):
    how, place = base64.urlsafe_b64decode(cursor + "=" * (-len(cursor) % 4)).decode().split(":")
    return int(place), how == "again"


class Handler(BaseHTTPRequestHandler):
    protocol_version, server_version, sys_version = "HTTP/1.1", "practice-api", ""

    def answer(self, status, body, **headers):
        data = (json.dumps(body) + "\n").encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        for name, value in headers.items():
            self.send_header(name.replace("_", "-"), value)
        self.end_headers()
        self.wfile.write(data)

    def body(self):
        return json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or "{}")

    def log_message(self, form, *values):
        print(form % values, flush=True)

    def do_GET(self):
        url = urlsplit(self.path)
        with LOCK:
            state = {**FRESH, **load("state.json", {})}
            if url.path == "/health":
                return self.answer(200, {"status": "ok", "today": state["today"]})
            if url.path == "/alerts":
                return self.answer(200, load("alerts.json", []))
            if url.path != "/deliveries":
                return self.answer(404, {"error": f"there is nothing at {url.path}"})
            if state["down"]:
                return self.answer(503, {"error": "the service is down"})
            if state["busy"] > 0:
                save("state.json", {**state, "busy": state["busy"] - 1})
                return self.answer(429, {"error": "too many requests"}, Retry_After="1")
        if self.headers.get("X-Api-Key") != KEY:
            return self.answer(401, {"error": "the header X-Api-Key is missing or wrong"})
        self.deliveries({name: values[-1] for name, values in parse_qs(url.query).items()}, state)

    def deliveries(self, asked, state):
        day, limit = asked.get("date", ""), asked.get("limit", "50")
        if not re.fullmatch(r"\d{4}-\d\d-\d\d", day):
            return self.answer(400, {"error": "date is missing or not like 2026-07-01"})
        if not limit.isdecimal() or not 1 <= int(limit) <= 200:
            return self.answer(400, {"error": "limit must be a whole number from 1 to 200"})
        try:
            place, again = unpack(asked["cursor"]) if "cursor" in asked else (0, False)
        except (ValueError, binascii.Error):
            return self.answer(400, {"error": "this cursor is not one of ours"})
        limit = int(limit)
        rows = [row for row in ROWS if row["delivered"][:10] == day and day < state["today"]]
        page = rows[place:place + limit]
        following = pack(place + limit) if place + limit < len(rows) else None
        if state["twice"] == day and place == limit and not again:
            following = pack(place, again=True)  # the fault: the second page comes once more
        self.answer(200, {"data": [record(row, state) for row in page], "next_cursor": following})

    def do_POST(self):
        path, body = urlsplit(self.path).path, self.body()
        with LOCK:
            if path == "/practice":
                save("state.json", {**FRESH, **load("state.json", {}), **body})
                return self.answer(200, load("state.json", {}))
            if path == "/alerts":
                alerts = load("alerts.json", [])
                alerts.append({"number": len(alerts) + 1, **body})
                save("alerts.json", alerts)
                return self.answer(201, {"received": len(alerts)})
        self.answer(404, {"error": f"there is nothing at {path}"})

    def do_DELETE(self):
        if self.path != "/alerts":
            return self.answer(404, {"error": f"there is nothing at {self.path}"})
        with LOCK:
            save("alerts.json", [])
        self.answer(200, {"received": 0})


if __name__ == "__main__":
    print("the practice API listens on port 8000", flush=True)
    ThreadingHTTPServer(("", 8000), Handler).serve_forever()
