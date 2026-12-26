"""Versioned, counterbalanced local pilot."""

import json
import random
from pathlib import Path

VERSION = "1.0.0-rc.1"
TASKS = json.loads((Path(__file__).parent / "pilot/tasks.json").read_bytes())
CODES = tuple(f"P{i:02}" for i in range(1, 6))


def plan(code):
    if code not in CODES:
        raise ValueError("Use the assigned pilot code P01 to P05.")
    tasks = list(TASKS)
    rng = random.Random(VERSION + code)
    rng.shuffle(tasks)
    return tasks
