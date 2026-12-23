"""A helper of the course. The practice faults need a place where they can stop a load in the middle.

Call halfway() between the DELETE and the INSERT of a load. On an ordinary day it does nothing.
After "python faults.py on kill" it ends the program at once, as the system does when the memory is full.
"""

import os
import signal
from pathlib import Path

SWITCH = Path(os.environ.get("PIPELINE_HOME", ".")) / "inbox" / ".kill"


def halfway():
    if SWITCH.exists():
        print("halfway through the load", flush=True)
        os.kill(os.getpid(), getattr(signal, "SIGKILL", signal.SIGTERM))
