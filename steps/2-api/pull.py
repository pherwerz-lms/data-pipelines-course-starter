"""Lands the deliveries of one or more days.

    python pull.py 2026-07-01 2026-07-02
"""

import os
import sys

from pipeline import api

if __name__ == "__main__":
    for day in sys.argv[1:]:
        print(day, api.land_deliveries(day, os.environ["DELIVERIES_API_KEY"]))
