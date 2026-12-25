"""Import the Ethio Language Box English to Nuer course locally."""
import argparse
import csv
import json
from pathlib import Path

FIELDS = "topic_id category lesson_title item_number english nuer".split()


def read_course(path):
    seen = set()
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        if reader.fieldnames != FIELDS:
            raise ValueError("Unexpected course header")
        for row in reader:
            if None in row or None in row.values() or any(
                not row[k].strip() for k in FIELDS[:-1]
            ):
                raise ValueError(f"Malformed row at line {reader.line_num}")
            key = row["topic_id"], row["item_number"]
            if key in seen or not all(s.isdecimal() for s in key):
                raise ValueError(f"Invalid or duplicate item {key}")
            seen.add(key)
            if not row["nuer"].strip() and not row["lesson_title"].strip().endswith(("- Exercise", "– Exercise")):
                raise ValueError(f"Unexpected missing translation at {key}")
            yield row
        if not seen:
            raise ValueError("Empty course")


def as_record(row):
    return {
        "id": f"elb-{row['topic_id']}-{row['item_number']}",
        "text": row["nuer"],
        "english_translation": row["english"],
        "metadata": {"source": "Ethio Language Box",
                     **{k: row[k] for k in FIELDS[:4]}},
    }
