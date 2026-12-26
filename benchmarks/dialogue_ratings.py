"""Flag missing or divergent judgments without inventing linguistic scores."""

import argparse
from collections import Counter
import csv
import json
from pathlib import Path

from benchmarks.dialogue_review import DIMENSIONS
from benchmarks.dialogue_screen import cases


def load(path, expected):
    with path.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    by_id = {r["id"]: r for r in rows}
    if len(rows) != len(by_id) or set(by_id) != set(expected):
        raise ValueError("Missing, duplicate or unexpected case IDs")
    return by_id


def reconcile(a, b, groups):
    pending, disputed, invalid = [], [], []
    passed = Counter()
    for uid, group in groups.items():
        pair = [a[uid], b[uid]]
        if any(r["valid"].strip().lower() == "no" for r in pair):
            invalid.append(uid)
            continue
        if any(
            r["valid"].strip().lower() != "yes"
            or any(r[d].strip() not in {"1", "2", "3", "4", "5"} for d in DIMENSIONS)
            for r in pair
        ):
            pending.append(uid)
            continue
        if any(abs(int(a[uid][d]) - int(b[uid][d])) >= 2 for d in DIMENSIONS):
            disputed.append(uid)
            continue
        if all(
            int(a[uid][d]) + int(b[uid][d]) >= 8 for d in ("meaning", "naturalness")
        ):
            passed[group] += 1
    return dict(
        pending=pending,
        disputed=disputed,
        invalid=invalid,
        provisional_passes=dict(passed),
        complete=not (pending or disputed or invalid),
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    folder = p.parse_args().folder
    groups = {r["id"]: r["group"] for r in cases()}
    a, b = [load(folder / f"reader-{k}.csv", groups) for k in "AB"]
    print(json.dumps(reconcile(a, b, groups), indent=2))
