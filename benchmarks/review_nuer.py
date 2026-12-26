"""Prepare private independent review sheets at the unique prompt level."""

import argparse
import csv
import json
from pathlib import Path
import random


def unique(records):
    prompts = {}
    for row in records:
        if (
            row["prompt"] in prompts
            and prompts[row["prompt"]]["generated"] != row["generated"]
        ):
            raise ValueError("Expected deterministic completions")
        prompts[row["prompt"]] = row
    return list(prompts.values())


def cell(text):
    return "'" + text if text.lstrip().startswith(("=", "+", "-", "@")) else text


def prepare(folder):
    rows = unique(json.loads((folder / "private.json").read_bytes()))
    counts = {
        k: sum(row[k] for row in rows)
        for k in (
            "empty",
            "repeated_trigram",
            "replacement",
            "non_nfc",
            "train_match",
            "capped",
        )
    }
    counts["prompts"] = len(rows)
    for seed, reviewer in enumerate(("A", "B")):
        order = list(enumerate(rows, 1))
        random.Random(seed).shuffle(order)
        with (folder / f"review-{reviewer}.csv").open(
            "x", newline="", encoding="utf-8-sig"
        ) as f:
            writer = csv.writer(f)
            writer.writerow(
                [
                    "case",
                    "prefix",
                    "full_output",
                    "empty",
                    "meaning_1_5",
                    "grammar_1_5",
                    "spelling_1_5",
                    "naturalness_1_5",
                    "language_switch",
                    "dialect_or_variant",
                    "notes",
                ]
            )
            for i, row in order:
                text = row["prompt"] + row["generated"]
                writer.writerow(
                    [i, cell(row["prompt"]), cell(text), row["empty"]] + [""] * 7
                )
    return counts


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    print(json.dumps(prepare(parser.parse_args().folder), indent=2))
