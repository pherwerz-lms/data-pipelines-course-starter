"""The delivery API: read every page of a day, and land it."""

import json
import os
import time

import requests

from pipeline.places import finish, landing_file

URL = os.environ.get("DELIVERIES_API_URL", "http://localhost:8000")
TRY_AGAIN = {429, 500, 502, 503, 504}


def get(path, params, key, tries=4, sleep=time.sleep):
    """One request. Waits 1, 2 and 4 seconds when the API is busy or down for a moment."""
    for attempt in range(1, tries + 1):
        try:
            answer = requests.get(URL + path, params=params, headers={"X-Api-Key": key}, timeout=(5, 30))
            if answer.status_code not in TRY_AGAIN:
                answer.raise_for_status()
                return answer.json()
            problem = f"status {answer.status_code}"
            wait = float(answer.headers.get("Retry-After", 2 ** (attempt - 1)))
        except (requests.ConnectionError, requests.Timeout) as error:
            problem, wait = type(error).__name__, 2 ** (attempt - 1)
        if attempt < tries:
            print(f"{path}: {problem}, waiting {wait:g} s")
            sleep(wait)
    raise RuntimeError(f"{path}: gave up after {tries} tries, last problem: {problem}")


def pages(day, key, limit=100):
    """The pages of a day, each a list of records."""
    params = {"date": day, "limit": limit}
    while True:
        body = get("/deliveries", params, key)
        yield body["data"]
        if body["next_cursor"] is None:
            return
        params["cursor"] = body["next_cursor"]


def land_deliveries(day, key):
    """Writes the records of a day as the API sent them, one per line. Returns how many."""
    path = landing_file("deliveries", day, "deliveries.jsonl")
    part, count = path.with_suffix(".part"), 0
    with open(part, "w", encoding="utf-8") as file:
        for page in pages(day, key):
            for record in page:
                file.write(json.dumps(record) + "\n")
                count += 1
    finish(part, path)
    return count
