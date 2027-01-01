"""Flag missing or divergent judgments without inventing linguistic scores."""

import argparse
from collections import Counter
import csv
import json
from pathlib import Path

from benchmarks.dialogue_review import DIMENSIONS, FIELDS
from benchmarks.dialogue_screen import cases


def load(path, expected):
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f, strict=True)
        fields = reader.fieldnames or []
        if len(fields) != len(FIELDS) or set(fields) != set(FIELDS):
            raise ValueError("Expected the original rating columns exactly once")
        rows = list(reader)
    if any(None in row or None in row.values() for row in rows):
        raise ValueError("Incorrect column count in rating sheet")
    by_id = {r["id"]: r for r in rows}
    if len(rows) != len(by_id) or set(by_id) != set(expected):
        raise ValueError("Missing, duplicate or unexpected case IDs")
    if any(r["category"] != expected[uid] for uid, r in by_id.items()):
        raise ValueError("Case category mismatch")
    if any(not r["conversation"].strip() for r in rows):
        raise ValueError("Missing rating transcript")
    return by_id


def reconcile(a, b, groups):
    pending, disputed, invalid = [], [], []
    unanswered = []
    passed = Counter()
    for uid, group in groups.items():
        pair = [a[uid], b[uid]]
        # Spreadsheet editors can rewrite embedded line endings.
        left, right = (r.get("conversation", "").splitlines() for r in pair)
        if left != right:
            raise ValueError(f"Different conversations for case {uid}")
        if any(r["valid"].strip().lower() == "no" for r in pair):
            invalid.append(uid)
            continue
        if any(r["valid"].strip().lower() != "yes" for r in pair):
            pending.append(uid)
            continue
        if left and left[-1].strip() in ("Assistant: [empty]", "Assistant: [blocked]"):
            unanswered.append(uid)
            continue
        if any(
            r[d].strip() not in {"1", "2", "3", "4", "5"}
            for r in pair for d in DIMENSIONS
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
        unanswered=unanswered,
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
