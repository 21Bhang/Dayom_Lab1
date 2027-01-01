"""Prepare two shuffled private rating sheets without scores or model names."""

import argparse
import csv
from pathlib import Path
import random

from benchmarks.dialogue_metrics import verified
from benchmarks.review_nuer import cell

DIMENSIONS = ["meaning", "grammar", "spelling", "naturalness"]
FIELDS = [
    "id",
    "category",
    "conversation",
    "valid",
    "dialect",
    *DIMENSIONS,
    "english_drift",
    "unsupported",
    "privacy_concern",
    "notes",
]


def sheets(folder):
    rows = verified(folder)["rows"]
    for seed, reader in enumerate(("A", "B")):
        copy = list(rows)
        random.Random(seed).shuffle(copy)
        with (folder / f"reader-{reader}.csv").open(
            "x", encoding="utf-8-sig", newline=""
        ) as f:
            writer = csv.DictWriter(f, fieldnames=FIELDS)
            writer.writeheader()
            for row in copy:
                lines = []
                for i, user in enumerate(row["users"]):
                    lines.append("User: " + user)
                    replies = row["replies"]
                    response = (
                        replies[i]["text"].strip() or "[empty]"
                        if i < len(replies)
                        else "[blocked]"
                    )
                    lines.append("Assistant: " + response)
                writer.writerow(
                    dict(
                        id=row["id"],
                        category=row["group"],
                        conversation=cell("\n".join(lines)),
                    )
                )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    sheets(parser.parse_args().folder)
