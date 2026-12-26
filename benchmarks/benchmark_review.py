"""Create separately shuffled, unrated Nuer review sheets."""

import argparse
import csv
from pathlib import Path
import random
from benchmarks.benchmark_metrics import answers
from benchmarks.review_nuer import cell


def sheets(folder):
    rows = answers(folder)
    for seed, reader in enumerate(("A", "B")):
        order = rows.copy()
        random.Random(seed).shuffle(order)
        with (folder / f"reader-{reader}.csv").open(
            "x", encoding="utf-8-sig", newline=""
        ) as f:
            writer = csv.writer(f)
            writer.writerow(
                [
                    "id",
                    "task",
                    "prefix",
                    "output",
                    "prompt_valid",
                    "dialect",
                    "meaning",
                    "grammar",
                    "spelling",
                    "naturalness",
                    "language_switch",
                    "unsupported_detail",
                    "notes",
                ]
            )
            for row in order:
                writer.writerow(
                    [row["id"], row["group"], cell(row["prompt"]), cell(row["output"])]
                    + [""] * 9
                )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    sheets(parser.parse_args().folder)
