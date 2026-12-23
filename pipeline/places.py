"""Where things lie. The only file that knows folders."""

import os
from pathlib import Path

HOME = Path(os.environ.get("PIPELINE_HOME", "."))
LANDING = HOME / "data" / "landing"
INBOX = HOME / "inbox"
WAREHOUSE = HOME / "data" / "warehouse.duckdb"


def landing_file(source, day, name):
    """data/landing/deliveries/date=2026-07-01/deliveries.jsonl"""
    folder = LANDING / source / f"date={day}"
    folder.mkdir(parents=True, exist_ok=True)
    return folder / name


def finish(part, path):
    """Gives a complete file its real name. Until then nobody can take it for complete."""
    os.replace(part, path)
    return path
