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


def validate_assignments(rows):
    """Ensure recorded attempts can belong to a balanced pilot visit."""
    tasks = tuple(t["id"] for t in TASKS)
    seen = set()
    counts = {}
    for row in rows:
        if not isinstance(row, dict) or row.get("version") != VERSION:
            raise ValueError("Archive the previous pilot before changing versions.")
        code, task, order = row.get("code"), row.get("task"), row.get("order")
        if (code not in CODES or task not in tasks or (code, task) in seen
                or row.get("status") not in ("rate", "skip")
                or order not in (["v4", "v5"], ["v5", "v4"])):
            raise ValueError("Invalid or duplicate pilot assignment.")
        seen.add((code, task))
        key = code, order[0]
        counts[key] = counts.get(key, 0) + 1
        if counts[key] > len(tasks) // 2:
            raise ValueError("Cannot restore a balanced pilot visit.")
