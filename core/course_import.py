"""Import the Ethio Language Box English to Nuer course locally."""

import argparse
import csv
import json
from pathlib import Path

FIELDS = "topic_id category lesson_title item_number english nuer".split()


def read_course(path):
    seen = set()
    lessons = {}
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        if reader.fieldnames != FIELDS:
            raise ValueError("Unexpected course header")
        for row in reader:
            if (
                None in row
                or None in row.values()
                or any(not row[k].strip() for k in FIELDS[:-1])
            ):
                raise ValueError(f"Malformed row at line {reader.line_num}")
            key = row["topic_id"], row["item_number"]
            # IDs become record keys and group items by topic. Do not let
            # padded or alternate decimal spellings create a second identity.
            if key in seen or any(
                not s.isascii() or not s.isdecimal() or (len(s) > 1 and s.startswith("0"))
                for s in key
            ):
                raise ValueError(f"Invalid or duplicate item at line {reader.line_num}")
            lesson = row["category"].strip(), row["lesson_title"].strip()
            if lessons.setdefault(row["topic_id"], lesson) != lesson:
                raise ValueError(f"Inconsistent topic at line {reader.line_num}")
            seen.add(key)
            if not row["nuer"].strip() and not row["lesson_title"].strip().endswith(
                ("- Exercise", "– Exercise")
            ):
                raise ValueError(f"Unexpected missing translation at {key}")
            yield row
        if not seen:
            raise ValueError("Empty course")


def as_record(row):
    return {
        "id": f"elb-{row['topic_id']}-{row['item_number']}",
        "text": row["nuer"],
        "english_translation": row["english"],
        "metadata": {"source": "Ethio Language Box", **{k: row[k] for k in FIELDS[:4]}},
    }


def export_course(path, destination):
    rows = list(read_course(path))
    destination.mkdir(parents=True, exist_ok=False)
    with (
        (destination / "pairs.jsonl").open("x", encoding="utf-8") as pairs,
        (destination / "exercises.jsonl").open("x", encoding="utf-8") as exercises,
    ):
        for row in rows:
            if row["nuer"].strip():
                print(json.dumps(as_record(row), ensure_ascii=False), file=pairs)
            else:
                print(json.dumps(row, ensure_ascii=False), file=exercises)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("destination", type=Path, help="New output directory")
    args = parser.parse_args()
    export_course(args.csv, args.destination)
